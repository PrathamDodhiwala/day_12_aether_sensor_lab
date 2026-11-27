import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title='AETHER | Sensor Intelligence', page_icon='🌿', layout='wide')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&family=Space+Grotesk:wght@500;700&display=swap');
.stApp{background:#f1f5ef;color:#17382f;font-family:'DM Sans',sans-serif}
[data-testid="stSidebar"]{background:#e1ece4;border-right:1px solid #c4d8cd}
.block-container{max-width:1450px;padding-top:2rem}
h1,h2,h3{font-family:'Space Grotesk',sans-serif;color:#17382f}
.hero{background:linear-gradient(115deg,#153c31,#27785d);color:#f4fff5;padding:35px;border-radius:22px;margin-bottom:24px}
.hero h1{color:white;font-size:3.3rem;margin:0;letter-spacing:-2px}.hero p{color:#c7e8d5;margin:8px 0}
.kpi{background:white;border:1px solid #d7e4d9;padding:19px;border-radius:16px;min-height:110px}
.kpi b{font-size:29px;color:#17382f}.kpi small{color:#647e70;letter-spacing:1px}
.stButton>button,.stDownloadButton>button{background:#226d54;color:white;border-radius:10px;border:0}
[data-testid="stMetric"]{background:white;border-radius:12px;padding:12px}
</style>''', unsafe_allow_html=True)

METRICS={'Temperature (°C)':'temperature','Humidity (%)':'humidity','Air quality (index)':'air_quality','Vibration (mm/s)':'vibration'}

def demo():
    rng=np.random.default_rng(12)
    n=24*12*7
    t=pd.date_range(end=pd.Timestamp.now().floor('5min'),periods=n,freq='5min')
    x=np.arange(n)
    frame=pd.DataFrame({'timestamp':t,
        'temperature':25+4*np.sin(2*np.pi*x/288)+rng.normal(0,.55,n),
        'humidity':58-9*np.sin(2*np.pi*x/288)+rng.normal(0,2,n),
        'air_quality':48+8*np.sin(2*np.pi*x/400)+rng.normal(0,4,n),
        'vibration':1.4+.18*np.sin(2*np.pi*x/95)+rng.normal(0,.12,n)})
    for idx in [280,740,1120,1610]:
        frame.loc[idx:idx+8,'temperature']+=rng.uniform(9,14)
        frame.loc[idx:idx+8,'vibration']+=rng.uniform(1.5,2.8)
    frame.loc[1300:1320,'air_quality']+=75
    return frame

def prepare(df):
    df=df.copy()
    df.columns=[str(c).strip().lower() for c in df.columns]
    if 'timestamp' not in df:
        raise ValueError('CSV needs a timestamp column.')
    df['timestamp']=pd.to_datetime(df['timestamp'],errors='coerce')
    df=df.dropna(subset=['timestamp']).sort_values('timestamp')
    available=[]
    for name in METRICS.values():
        if name in df:
            df[name]=pd.to_numeric(df[name],errors='coerce')
            if df[name].notna().sum()>=5:
                available.append(name)
    if not available:
        raise ValueError('Provide at least one numeric sensor column with 5 valid readings: '+', '.join(METRICS.values()))
    df=df.drop_duplicates(subset=['timestamp'],keep='last').reset_index(drop=True)
    if len(df)<5:
        raise ValueError('At least five timestamped records are required.')
    return df,available

def detect(df,col,window,multiplier):
    values=df[col]
    min_periods=max(3,window//3)
    baseline=values.rolling(window,min_periods=min_periods,center=True).median()
    deviation=(values-baseline).abs()
    mad=deviation.rolling(window,min_periods=min_periods,center=True).median()
    scale=1.4826*mad
    # A small floor prevents near-constant signals from producing spurious alerts.
    floor=max(float(values.std(skipna=True))*0.05,1e-6)
    threshold=multiplier*scale.clip(lower=floor)
    flagged=(deviation>threshold)&baseline.notna()&values.notna()
    result=df[['timestamp',col]].copy()
    result['baseline']=baseline
    result['deviation']=deviation
    result['threshold']=threshold
    result['anomaly']=flagged
    return result

def themed(fig,height=420):
    fig.update_layout(height=height,paper_bgcolor='#ffffff',plot_bgcolor='#ffffff',
        font=dict(color='#254b3d'),margin=dict(l=25,r=20,t=35,b=30),
        xaxis=dict(gridcolor='#e6eee8'),yaxis=dict(gridcolor='#e6eee8'),
        legend=dict(orientation='h',y=1.12))
    return fig

def kpi(label,value,note):
    st.markdown(f'<div class="kpi"><small>{label.upper()}</small><br><b>{value}</b><br><small>{note}</small></div>',unsafe_allow_html=True)

st.sidebar.title('🌿 AETHER')
st.sidebar.caption('SENSOR INTELLIGENCE / DAY 12')
source=st.sidebar.radio('DATA SOURCE',['Built-in demo','Upload CSV'])
if source=='Built-in demo':
    raw=demo()
else:
    uploaded=st.sidebar.file_uploader('Upload timestamped sensor CSV',type=['csv'])
    if uploaded is None:
        st.title('AETHER · Sensor Intelligence')
        st.info('Upload a CSV with timestamp and at least one sensor column, or choose Built-in demo.')
        st.stop()
    try:
        raw=pd.read_csv(uploaded)
    except Exception as e:
        st.error(f'Cannot read CSV: {e}')
        st.stop()
try:
    data,available=prepare(raw)
except Exception as e:
    st.error(str(e));st.stop()

labels={v:k for k,v in METRICS.items()}
selected=st.sidebar.selectbox('SENSOR CHANNEL',available,format_func=lambda x:labels[x])
window=st.sidebar.slider('Rolling window (readings)',5,121,25,step=2)
sensitivity=st.sidebar.slider('Anomaly threshold (MAD multiples)',2.0,8.0,4.0,step=.5)
page=st.sidebar.radio('WORKSPACE',['Mission Control','Signal Explorer','Anomaly Journal','Data Studio'])

result=detect(data,selected,window,sensitivity)
valid=result[selected].dropna()
alerts=result[result['anomaly']].copy()

st.markdown('<div class="hero"><div style="letter-spacing:3px;font-size:12px">AETHER / ENVIRONMENTAL INTELLIGENCE</div><h1>Make signals meaningful.</h1><p>Explore sensor behaviour, detect unusual readings, and investigate changing conditions.</p></div>',unsafe_allow_html=True)

if page=='Mission Control':
    a,b,c,d=st.columns(4)
    with a:kpi('Observations',f'{len(data):,}','Timestamped records')
    with b:kpi('Channels',len(available),'Available sensors')
    with c:kpi('Flagged readings',len(alerts),'Selected channel')
    with d:kpi('Alert rate',f'{len(alerts)/max(len(valid),1)*100:.1f}%','Valid channel readings')
    st.subheader('Signal monitor')
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=result.timestamp,y=result[selected],mode='lines',name='Reading',line=dict(color='#23866b',width=1.7)))
    fig.add_trace(go.Scatter(x=result.timestamp,y=result.baseline,mode='lines',name='Rolling median',line=dict(color='#e8a64e',width=2)))
    if len(alerts):fig.add_trace(go.Scatter(x=alerts.timestamp,y=alerts[selected],mode='markers',name='Flagged',marker=dict(color='#df594a',size=9,symbol='x')))
    fig.update_layout(xaxis_title='Time',yaxis_title=labels[selected])
    st.plotly_chart(themed(fig),use_container_width=True)
    l,r=st.columns(2)
    with l:
        st.subheader('Latest readings')
        st.dataframe(result[['timestamp',selected,'anomaly']].tail(12).sort_values('timestamp',ascending=False),hide_index=True,use_container_width=True)
    with r:
        st.subheader('Channel summary')
        st.dataframe(pd.DataFrame({'Statistic':['Mean','Median','Minimum','Maximum','Std. deviation'],
            'Value':[valid.mean(),valid.median(),valid.min(),valid.max(),valid.std()]}).round(3),hide_index=True,use_container_width=True)

elif page=='Signal Explorer':
    st.subheader('Explore temporal patterns')
    resample=st.selectbox('Aggregation interval',['Raw readings','Hourly','Daily'])
    if resample=='Raw readings':series=data[['timestamp',selected]].dropna()
    else:
        freq='h' if resample=='Hourly' else 'D'
        series=data.set_index('timestamp')[[selected]].resample(freq).mean().dropna().reset_index()
    fig=go.Figure(go.Scatter(x=series.timestamp,y=series[selected],mode='lines',fill='tozeroy',line=dict(color='#347f68',width=2),fillcolor='rgba(52,127,104,.12)'))
    fig.update_layout(xaxis_title='Time',yaxis_title=labels[selected])
    st.plotly_chart(themed(fig),use_container_width=True)
    st.subheader('Compare channels')
    if len(available)>1:
        comparison=data[['timestamp']+available].set_index('timestamp').resample('h').mean()
        # Z-score normalisation enables visual comparison of different units.
        normalized=(comparison-comparison.mean())/comparison.std().replace(0,np.nan)
        fig2=go.Figure()
        for col in available:fig2.add_trace(go.Scatter(x=normalized.index,y=normalized[col],name=labels[col],mode='lines'))
        fig2.update_layout(yaxis_title='Standardised value (z-score)',xaxis_title='Time')
        st.plotly_chart(themed(fig2),use_container_width=True)
        st.caption('Comparison is standardised; the lines do not represent original sensor units.')
    else:st.info('Upload more sensor channels to compare their patterns.')

elif page=='Anomaly Journal':
    st.subheader('Flagged event journal')
    st.caption('Rolling median and median absolute deviation (MAD) flag unusual readings; flags are not confirmed faults.')
    if alerts.empty:st.success('No readings exceed the current threshold. Adjust the sensitivity to investigate further.')
    else:
        view=alerts[['timestamp',selected,'baseline','deviation','threshold']].copy()
        st.dataframe(view.round(3),hide_index=True,use_container_width=True)
        st.download_button('Download flagged events',view.to_csv(index=False).encode(),file_name='aether_anomalies.csv',mime='text/csv')
    st.subheader('Alerts by day')
    daily=result.assign(day=result.timestamp.dt.date).groupby('day')['anomaly'].sum().reset_index()
    fig=go.Figure(go.Bar(x=daily.day,y=daily.anomaly,marker_color='#d47b4e'))
    fig.update_layout(xaxis_title='Day',yaxis_title='Flagged readings')
    st.plotly_chart(themed(fig,330),use_container_width=True)

elif page=='Data Studio':
    st.subheader('Dataset and quality inspection')
    st.dataframe(data.head(30),hide_index=True,use_container_width=True)
    quality=pd.DataFrame({'Sensor':available,'Valid readings':[int(data[c].notna().sum()) for c in available],
        'Missing readings':[int(data[c].isna().sum()) for c in available]})
    st.dataframe(quality,hide_index=True,use_container_width=True)
    st.subheader('Export analysis')
    export=result.copy()
    export['channel']=selected
    a,b=st.columns(2)
    with a:st.download_button('Download analysed readings',export.to_csv(index=False).encode(),file_name='aether_sensor_analysis.csv',mime='text/csv',use_container_width=True)
    with b:st.download_button('Download cleaned dataset',data.to_csv(index=False).encode(),file_name='aether_cleaned_data.csv',mime='text/csv',use_container_width=True)

st.divider()
st.caption('AETHER · DAY 12/60 · Statistical sensor screening · Demo data is synthetic and does not represent a real monitoring system.')
