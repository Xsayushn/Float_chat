import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

def map_profiles(df_profiles: pd.DataFrame):
    if df_profiles.empty:
        return None
    if not set(["latitude", "longitude"]).issubset(df_profiles.columns):
        return None

    fig = px.scatter_mapbox(
        df_profiles,
        lat="latitude",
        lon="longitude",
        hover_name="profile_id" if "profile_id" in df_profiles.columns else None,
        hover_data=[c for c in ["float_id", "date"] if c in df_profiles.columns],
        zoom=3,
        height=450
    )
    fig.update_layout(mapbox_style="open-street-map")
    fig.update_layout(margin={"r":0,"t":0,"l":0,"b":0})
    return fig

def depth_profile_plot(df_meas: pd.DataFrame, variable="temperature"):
    if df_meas.empty:
        return None
    if "pressure" not in df_meas.columns or variable not in df_meas.columns:
        return None

    df_meas = df_meas.dropna(subset=["pressure", variable])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_meas[variable], y=df_meas["pressure"], mode="lines+markers"))
    fig.update_yaxes(autorange="reversed", title="Pressure (dbar)")
    fig.update_xaxes(title=variable.capitalize())
    fig.update_layout(height=450)
    return fig
