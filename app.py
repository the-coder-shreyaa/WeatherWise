import streamlit as st
import pandas as pd
import plotly.express as px

from weather_service import (
    search_city,
    get_weather,
    get_air_quality,
    get_weather_condition,
    WeatherAPIError
)

from database import (
    init_db,
    add_history,
    get_history,
    clear_history,
    add_favorite,
    remove_favorite,
    get_favorites
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="WeatherWise",
    page_icon="🌦️",
    layout="wide"
)

init_db()


# --------------------------------------------------
# LIGHT THEME CSS
# --------------------------------------------------

st.markdown("""
<style>

.stApp {
    background: #f3f7fc;
    color: #243247;
}

[data-testid="stHeader"] {
    background: rgba(243,247,252,0.9);
}

[data-testid="stSidebar"] {
    background: #e9f1fb;
    border-right: 1px solid #dce7f3;
}

[data-testid="stSidebar"] * {
    color: #263b55;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

.hero {
    background: linear-gradient(120deg, #dceeff, #e9f8f8);
    padding: 30px;
    border-radius: 20px;
    border: 1px solid #d2e5f5;
    margin-bottom: 25px;
}

.hero h1 {
    color: #183b63;
    font-size: 2.4rem;
    font-weight: 750;
    margin: 0;
}

.hero p {
    color: #55718e;
    font-size: 1rem;
    margin-top: 8px;
    margin-bottom: 0;
}

h1, h2, h3, h4 {
    color: #203b5b !important;
}

p, label, span {
    color: #40546d;
}

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #dfe9f3;
    padding: 18px;
    border-radius: 15px;
    box-shadow: 0 3px 12px rgba(39, 75, 112, 0.05);
}

div[data-testid="stMetricLabel"] {
    color: #60758d;
}

div[data-testid="stMetricValue"] {
    color: #183b63;
    font-weight: 700;
}

div[data-testid="stForm"] {
    background: #ffffff;
    padding: 18px;
    border: 1px solid #dfe9f3;
    border-radius: 15px;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 10px;
    border: 1px solid #c8dced;
    background: #ffffff;
    color: #24547f;
    font-weight: 600;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #e6f3ff;
    color: #174b7a;
    border-color: #8dbde4;
}

button[kind="primary"] {
    background: #2878bd;
    color: white;
    border: none;
}

button[kind="primary"]:hover {
    background: #1c639f;
    color: white;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background: #ffffff;
    border-color: #d5e2ef;
    border-radius: 9px;
}

[data-testid="stDataFrame"] {
    background: #ffffff;
    border-radius: 12px;
    border: 1px solid #dfe9f3;
}

hr {
    border-color: #dce7f3;
}

.small-note {
    color: #8294a8;
    font-size: 0.82rem;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# CACHED API FUNCTIONS
# --------------------------------------------------

@st.cache_data(ttl=600, show_spinner=False)
def cached_search(name):
    return search_city(name)


@st.cache_data(ttl=600, show_spinner=False)
def cached_weather(lat, lon, timezone_name):
    return get_weather(lat, lon, timezone_name)


@st.cache_data(ttl=600, show_spinner=False)
def cached_air(lat, lon, timezone_name):
    return get_air_quality(lat, lon, timezone_name)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def convert_temp(value, unit):
    return value * 9 / 5 + 32 if unit == "°F" else value


def convert_wind(value, unit):
    return value * 0.621371 if unit == "mph" else value


def aqi_label(value):

    if value is None:
        return "Unavailable"

    if value <= 50:
        return "Good"

    if value <= 100:
        return "Moderate"

    if value <= 150:
        return "Unhealthy for sensitive groups"

    if value <= 200:
        return "Unhealthy"

    if value <= 300:
        return "Very unhealthy"

    return "Hazardous"


def build_insights(current, daily, air):

    notes = []
    tips = []

    temp = current.get("temperature_2m", 0)
    wind = current.get("wind_speed_10m", 0)

    rain = (
        daily.get("precipitation_probability_max") or [0]
    )[0]

    aqi = (
        (air.get("current") or {}).get("us_aqi")
        if air else None
    )

    if temp >= 40:
        notes.append(
            "Very high temperature: limit prolonged outdoor exposure."
        )

    elif temp >= 35:
        notes.append(
            "High temperature: take breaks and stay hydrated."
        )

    if rain >= 60:
        notes.append(
            "High chance of rain: consider carrying an umbrella."
        )

    if wind >= 40:
        notes.append(
            "Strong winds are forecast: use caution outdoors."
        )

    if aqi is not None and aqi > 100:
        notes.append(
            "Air quality may affect sensitive groups. Check local guidance."
        )

    if not notes:
        notes.append(
            "No alerts were triggered by WeatherWise's configured thresholds."
        )

    if temp >= 30:
        tips.append(
            "Carry water if you will be outdoors."
        )

    if rain < 30:
        tips.append(
            "Rain probability is relatively low in the daily forecast."
        )

    if temp < 18:
        tips.append(
            "A light jacket may be useful."
        )

    if not tips:
        tips.append(
            "Check the hourly forecast before making outdoor plans."
        )

    return notes, tips


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🌦️ WeatherWise")
st.sidebar.caption("Smart Weather Intelligence")

st.sidebar.divider()

temp_unit = st.sidebar.selectbox(
    "Temperature",
    ["°C", "°F"]
)

wind_unit = st.sidebar.selectbox(
    "Wind speed",
    ["km/h", "mph"]
)

st.sidebar.divider()

# Favourite cities

st.sidebar.subheader("⭐ Favourite cities")

favorites = get_favorites()

if favorites:

    for fav in favorites:

        c1, c2 = st.sidebar.columns([3, 1])

        if c1.button(
            fav,
            key=f"fav_{fav}",
            use_container_width=True
        ):
            st.session_state.selected_city_name = fav
            st.rerun()

        if c2.button(
            "×",
            key=f"remove_{fav}"
        ):
            remove_favorite(fav)
            st.rerun()

else:
    st.sidebar.caption("No favourites saved yet.")

st.sidebar.divider()

# Recent searches

st.sidebar.subheader("🕘 Recent searches")

for item in get_history(5):
    st.sidebar.write(f"• {item}")

if st.sidebar.button(
    "Clear search history",
    use_container_width=True
):
    clear_history()
    st.rerun()

if st.sidebar.button(
    "↻ Refresh weather data",
    use_container_width=True
):
    cached_search.clear()
    cached_weather.clear()
    cached_air.clear()
    st.rerun()


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>🌦️ WeatherWise</h1>
    <p>
        Live weather conditions · 7-day forecast ·
        Air quality · Smart weather insights
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# CITY SEARCH
# --------------------------------------------------

st.subheader("🔎 Find a location")

default_city = st.session_state.get(
    "selected_city_name",
    ""
)

with st.form("search_form"):

    query = st.text_input(
        "City name",
        value=default_city,
        placeholder="Try Bhopal, Indore or London"
    )

    submitted = st.form_submit_button(
        "Search weather",
        use_container_width=True
    )


if submitted:

    st.session_state.pop(
        "selected_location",
        None
    )

    st.session_state.selected_city_name = query.strip()

    st.session_state.pop(
        "city_choices",
        None
    )

    if query.strip():

        try:

            results = cached_search(query.strip())

            if results:
                st.session_state.city_choices = results

            else:
                st.warning(
                    "No matching city found. Try another spelling."
                )

        except WeatherAPIError as exc:
            st.error(str(exc))

    else:
        st.warning("Enter a city name first.")


# --------------------------------------------------
# LOCATION SELECTION
# --------------------------------------------------

if st.session_state.get("city_choices"):

    choices = st.session_state.city_choices

    labels = [
        ", ".join(
            x for x in [
                c["name"],
                c.get("admin"),
                c.get("country")
            ]
            if x
        )
        for c in choices
    ]

    selected_label = st.selectbox(
        "Select the matching location",
        labels
    )

    chosen = choices[labels.index(selected_label)]

    if st.button(
        "Load this location",
        type="primary"
    ):

        st.session_state.selected_location = chosen
        st.session_state.selected_city_name = chosen["name"]

        st.session_state.pop(
            "city_choices",
            None
        )

        st.rerun()


# --------------------------------------------------
# LOAD SELECTED LOCATION
# --------------------------------------------------

location = st.session_state.get(
    "selected_location"
)

if (
    location is None
    and st.session_state.get("selected_city_name")
):

    try:

        found = cached_search(
            st.session_state.selected_city_name
        )

        if found:

            location = found[0]

            st.session_state.selected_location = location

    except WeatherAPIError as exc:
        st.error(str(exc))


# --------------------------------------------------
# WEATHER DASHBOARD
# --------------------------------------------------

if location:

    city = location["name"]
    country = location.get("country", "")

    lat = location["latitude"]
    lon = location["longitude"]

    tz_name = location.get("timezone", "auto")

    # Avoid duplicate history entries on ordinary reruns
    if st.session_state.get("_history_logged_for") != city:

        add_history(city)
        st.session_state._history_logged_for = city

    top1, top2 = st.columns([4, 1])

    top1.subheader(
        f"📍 {city}{', ' + country if country else ''}"
    )

    current_favorites = get_favorites()

    if city not in current_favorites:

        if top2.button("☆ Save city"):

            add_favorite(city)
            st.rerun()

    else:
        top2.caption("⭐ Saved")

    try:

        with st.spinner(
            "Loading live weather and forecast..."
        ):

            weather = cached_weather(
                lat,
                lon,
                tz_name
            )

            air = cached_air(
                lat,
                lon,
                tz_name
            )

        current = weather["current"]
        daily = weather["daily"]
        hourly = weather["hourly"]

        condition, emoji = get_weather_condition(
            current.get("weather_code", -1)
        )

        current_temp = convert_temp(
            current["temperature_2m"],
            temp_unit
        )

        feels = convert_temp(
            current["apparent_temperature"],
            temp_unit
        )

        wind = convert_wind(
            current["wind_speed_10m"],
            wind_unit
        )

        # ------------------------------------------
        # CURRENT CONDITIONS
        # ------------------------------------------

        st.markdown("### 🌤️ Current conditions")

        st.markdown(
            f"## {emoji} {condition}"
        )

        a, b, c, d = st.columns(4)

        a.metric(
            "Temperature",
            f"{current_temp:.1f} {temp_unit}"
        )

        b.metric(
            "Feels like",
            f"{feels:.1f} {temp_unit}"
        )

        c.metric(
            "Humidity",
            f'{current["relative_humidity_2m"]}%'
        )

        d.metric(
            "Wind",
            f"{wind:.1f} {wind_unit}"
        )

        # ------------------------------------------
        # AIR QUALITY
        # ------------------------------------------

        st.markdown("### 🌱 Air quality")

        aq = air.get("current") or {}

        aqi = aq.get("us_aqi")

        if aqi is not None:

            a, b, c = st.columns(3)

            a.metric(
                "US AQI",
                f"{aqi}",
                aqi_label(aqi)
            )

            b.metric(
                "PM2.5",
                f'{aq.get("pm2_5", "—")} µg/m³'
            )

            c.metric(
                "PM10",
                f'{aq.get("pm10", "—")} µg/m³'
            )

        else:

            st.info(
                "Air quality values are not currently available for this location."
            )

        # ------------------------------------------
        # NEXT 24 HOURS
        # ------------------------------------------

        st.markdown("### 🕒 Next 24 hours")

        hourly_df = pd.DataFrame({

            "Time": pd.to_datetime(
                hourly["time"]
            ),

            "Temperature": hourly["temperature_2m"],

            "Rain probability": hourly[
                "precipitation_probability"
            ]

        })

        current_time = pd.to_datetime(
            current["time"]
        )

        hourly_df = hourly_df[
            hourly_df["Time"] >= current_time
        ].head(24).copy()

        hourly_df["Temperature"] = (
            hourly_df["Temperature"].map(
                lambda x: convert_temp(x, temp_unit)
            )
        )

        hourly_df["Hour"] = (
            hourly_df["Time"].dt.strftime("%a %H:%M")
        )

        fig = px.line(
            hourly_df,
            x="Hour",
            y="Temperature",
            markers=True,
            title=f"Hourly temperature ({temp_unit})"
        )

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#40546d"),
            title_font_color="#203b5b",
            margin=dict(l=20, r=20, t=55, b=20)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        rain_fig = px.bar(
            hourly_df,
            x="Hour",
            y="Rain probability",
            title="Hourly precipitation probability (%)"
        )

        rain_fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#40546d"),
            title_font_color="#203b5b",
            margin=dict(l=20, r=20, t=55, b=20)
        )

        st.plotly_chart(
            rain_fig,
            use_container_width=True
        )

        # ------------------------------------------
        # 7 DAY FORECAST
        # ------------------------------------------

        st.markdown("### 📅 7-day forecast")

        daily_df = pd.DataFrame({

            "Date": pd.to_datetime(
                daily["time"]
            ).strftime("%a, %d %b"),

            "Weather code": daily["weather_code"],

            "Maximum": daily["temperature_2m_max"],

            "Minimum": daily["temperature_2m_min"],

            "Rain chance": daily[
                "precipitation_probability_max"
            ],

            "Max wind": daily[
                "wind_speed_10m_max"
            ]

        })

        daily_df["Condition"] = (
            daily_df["Weather code"].map(
                lambda x: get_weather_condition(x)[0]
            )
        )

        daily_df["Maximum"] = (
            daily_df["Maximum"].map(
                lambda x: round(
                    convert_temp(x, temp_unit), 1
                )
            )
        )

        daily_df["Minimum"] = (
            daily_df["Minimum"].map(
                lambda x: round(
                    convert_temp(x, temp_unit), 1
                )
            )
        )

        daily_df["Max wind"] = (
            daily_df["Max wind"].map(
                lambda x: round(
                    convert_wind(x, wind_unit), 1
                )
            )
        )

        st.dataframe(
            daily_df[
                [
                    "Date",
                    "Condition",
                    "Maximum",
                    "Minimum",
                    "Rain chance",
                    "Max wind"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        daily_chart = px.line(
            daily_df,
            x="Date",
            y=["Maximum", "Minimum"],
            markers=True,
            title=f"7-day temperature trend ({temp_unit})"
        )

        daily_chart.update_layout(
            template="plotly_white",
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#40546d"),
            title_font_color="#203b5b",
            margin=dict(l=20, r=20, t=55, b=20)
        )

        st.plotly_chart(
            daily_chart,
            use_container_width=True
        )

        # ------------------------------------------
        # WEATHER INSIGHTS
        # ------------------------------------------

        st.markdown("### 💡 Weather insights")

        alerts, tips = build_insights(
            current,
            daily,
            air
        )

        for item in alerts:
            st.warning(item)

        st.markdown("#### Suggestions")

        for item in tips:
            st.info(item)

        # ------------------------------------------
        # SUNRISE AND SUNSET
        # ------------------------------------------

        st.markdown("### 🌅 Sunrise and sunset")

        x, y = st.columns(2)

        x.metric(
            "Sunrise",
            daily["sunrise"][0].split("T")[-1]
        )

        y.metric(
            "Sunset",
            daily["sunset"][0].split("T")[-1]
        )

        # ------------------------------------------
        # CSV DOWNLOAD
        # ------------------------------------------

        csv = daily_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇️ Download 7-day forecast (CSV)",
            csv,
            file_name=(
                f"{city.lower().replace(' ', '_')}_forecast.csv"
            ),
            mime="text/csv"
        )

        st.caption(
            "Forecasts and air-quality estimates are provided by Open-Meteo. "
            "Values may differ from local official advisories."
        )

    except (
        WeatherAPIError,
        KeyError,
        TypeError,
        ValueError
    ) as exc:

        st.error(
            f"Could not load the weather dashboard: {exc}"
        )

else:

    st.info(
        "Search for a city to view its weather dashboard."
    )