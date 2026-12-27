import pandas as pd
import numpy as np
import streamlit as st
import joblib

st.set_page_config(
    page_title="IPL Match Prediction",
    layout='centered',
    page_icon='🏏'
)
# ---------- Load model ----------
@st.cache_resource
def load_model():
    return joblib.load("../Models/ipl_pred_model.pkl")

model =load_model()
# ---------- Header ----------
st.title("🏏 Ipl Match Win Prediction")
st.divider()
batting_team=st.selectbox("Batting_Team",options=['Sunrisers Hyderabad',
      'Mumbai Indians',
      'Royal Challengers Bangalore',
      'Kings XI Punjab'   ,'Rajasthan Royals',
      'Kolkata Knight Riders',
      'Delhi Capitals',
      'Chennai Super Kings'])

bolling_team=st.selectbox("bolling_team",options=['Rajasthan Royals',
      'Kolkata Knight Riders',
      'Delhi Capitals',
      'Chennai Super Kings',  'Sunrisers Hyderabad',
      'Mumbai Indians',
      'Royal Challengers Bangalore',
      'Kings XI Punjab'
      ])

city=st.selectbox("City",options=['Chennai', 'Mumbai', 'Bangalore', 'Jaipur', 'Chandigarh',
       'Dharamsala', 'Mohali', 'Delhi', 'Kolkata', 'Centurion',
       'Hyderabad', 'Johannesburg', 'Kimberley', 'Pune', 'Ranchi',
       'Durban', 'Indore', 'Abu Dhabi', 'East London', 'Visakhapatnam',
       'Bloemfontein', 'Bengaluru', 'Cuttack', 'Ahmedabad', 'Cape Town',
       'Sharjah', 'Raipur', 'Port Elizabeth', 'Nagpur'])
col1 ,col2,col3,col4 =st.columns(4)
with col1:
 traget=st.number_input("Tager Score")
with col2:
   curr_score=st.number_input("Score")
with col3:
   over=st.number_input("Over Completed")
with col4:
 wickets=st.number_input("Wicktes",min_value=0,max_value=10)
if  st.button("probability"):
   
   balls_left=120-(over*6)

   runs_left=traget-curr_score

   crr=curr_score/over

   rrr=(runs_left*6)/balls_left

   wicktes=10-wickets

   input_df=pd.DataFrame({
         'batting_team':[batting_team],
         'bowling_team':[bolling_team],
         'city':[city],
         'left_runs':[runs_left],
         'balls_left':[balls_left],
         'wickets_left':[wicktes],
         'total_runs_x':[traget],
         'crr':[crr],
         'rrr':[rrr]
      })
   result=model.predict_proba(input_df)
   win=result[0][1]
   loss=result[0][0]
   

   st.text(f"{batting_team} win probability: {str(round(win*100))}%")
   st.text(f"{bolling_team} win probability: {str(round(loss*100))}%")