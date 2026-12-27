# ============================================================
# FILE: app.py
# PURPOSE: Streamlit UI for IPL Match Prediction
# SENDS: Only raw inputs to FastAPI (target, curr_score, over, wickets)
# NO CALCULATIONS IN FRONTEND — Everything is done by the backend.
# ============================================================

import streamlit as st
import requests
import pandas as pd

# ============================================
# 1. PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="IPL Match Predictor 2025",
    layout='centered',
    page_icon='🏏',
    initial_sidebar_state='collapsed'
)

# ============================================
# 2. API ENDPOINT
# ============================================
API_URL = "http://localhost:8000/predition"

# ============================================
# 3. CUSTOM CSS (For Professional Look)
# ============================================
st.markdown("""
    <style>
        .main > div {
            padding: 0rem 1rem;
        }
        .match-card {
            background-color: #f8f9fa;
            padding: 1.2rem;
            border-radius: 12px;
            border: 1px solid #e9ecef;
            margin-bottom: 0.5rem;
        }
        .team-badge {
            display: inline-block;
            padding: 0.2rem 0.8rem;
            background-color: #0a1e3c;
            color: white;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.8rem;
        }
    </style>
""", unsafe_allow_html=True)

# ============================================
# 4. HEADER
# ============================================
st.markdown("""
    <div style="text-align: center; padding: 0.5rem 0;">
        <h1 style="font-size: 2.8rem; margin-bottom: 0;">🏏 IPL Match Predictor</h1>
        <p style="color: #5e6f8d; font-size: 1.1rem; margin-top: -0.3rem;">
            Enter match details — backend calculates everything
        </p>
    </div>
""", unsafe_allow_html=True)

st.divider()

# ============================================
# 5. TEAMS & CITY LISTS
# ============================================
TEAMS = [
    'Sunrisers Hyderabad', 'Mumbai Indians', 'Royal Challengers Bangalore',
    'Kings XI Punjab', 'Rajasthan Royals', 'Kolkata Knight Riders',
    'Delhi Capitals', 'Chennai Super Kings'
]

CITIES = [
    'Chennai', 'Mumbai', 'Bangalore', 'Jaipur', 'Chandigarh',
    'Dharamsala', 'Mohali', 'Delhi', 'Kolkata', 'Centurion',
    'Hyderabad', 'Johannesburg', 'Kimberley', 'Pune', 'Ranchi',
    'Durban', 'Indore', 'Abu Dhabi', 'East London', 'Visakhapatnam',
    'Bloemfontein', 'Bengaluru', 'Cuttack', 'Ahmedabad', 'Cape Town',
    'Sharjah', 'Raipur', 'Port Elizabeth', 'Nagpur'
]

# ============================================
# 6. SECTION: MATCH CONTEXT
# ============================================
st.markdown("### 📋 Match Context")

col1, col2, col3 = st.columns(3)

with col1:
    batting_team = st.selectbox(
        "🏏 Batting Team",
        options=TEAMS,
        index=0,
        help="The team currently batting (chasing the target)"
    )

with col2:
    bowling_team = st.selectbox(
        "🎯 Bowling Team",
        options=TEAMS,
        index=1,
        help="The team currently bowling (defending the target)"
    )

with col3:
    city = st.selectbox(
        "📍 Venue / City",
        options=CITIES,
        index=0,
        help="Where the match is being played"
    )

st.markdown("""
    <div style="background: #f0f4f8; padding: 0.8rem; border-radius: 8px; text-align: center; margin-bottom: 1rem;">
        <span style="font-weight: 600; color: #0a1e3c;">
            🏏 Batting: <span style="color: #1e4a7a;">{batting}</span>  
            &nbsp;|&nbsp; 
            🎯 Bowling: <span style="color: #1e4a7a;">{bowling}</span>  
            &nbsp;|&nbsp; 
            📍 Venue: <span style="color: #1e4a7a;">{city}</span>
        </span>
    </div>
""".format(batting=batting_team, bowling=bowling_team, city=city), unsafe_allow_html=True)

st.divider()

# ============================================
# 7. SECTION: MATCH STATE (Raw Inputs Only)
# ============================================
st.markdown("### 📊 Match State")
st.markdown("*Enter the raw match data — backend handles all calculations*")

col1, col2, col3, col4 = st.columns(4)

with col1:
    target = st.number_input(
        "🎯 Target",
        min_value=1,
        step=1,
        value=180,
        help="Total runs the batting team needs to chase"
    )

with col2:
    curr_score = st.number_input(
        "🏏 Current Score",
        min_value=0,
        step=1,
        value=100,
        help="Runs scored by batting team so far"
    )

with col3:
    overs = st.number_input(
        "⏱️ Overs Completed",
        min_value=0.0,
        max_value=20.0,
        step=0.1,
        value=10.0,
        help="Overs bowled so far (e.g., 12.3 means 12 overs and 3 balls)"
    )

with col4:
    wickets_fallen = st.number_input(
        "📉 Wickets Fallen",
        min_value=0,
        max_value=10,
        step=1,
        value=3,
        help="Number of wickets lost by batting team"
    )
st.divider()
if overs > 0:
    # Calculate current run rate (CRR)
    current_run_rate = curr_score / overs
    
    # Calculate required run rate (RRR)
    # If overs < 20, calculate RRR for the remaining overs
    if overs < 20:
        required_run_rate = (target - curr_score) / (20 - overs)
    else:
        required_run_rate = 0.0
    
    # Display three live metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📈 Current Run Rate", f"{current_run_rate:.2f}")
    with col2:
        st.metric("📊 Required Run Rate", f"{required_run_rate:.2f}")
    with col3:
        st.metric("🪄 Wickets Remaining", 10 - wickets_fallen)

# ============================================
# 8. SECTION: PREDICT BUTTON
# ============================================
st.divider()

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    predict_button = st.button(
        "🚀 Predict Match Outcome",
        type="primary",
        use_container_width=True
    )

# ============================================
# 9. PREDICTION LOGIC
# ============================================
if predict_button:

    # --- 9a. Input Validation ---
    errors = []

    if batting_team == bowling_team:
        errors.append("❌ Batting team and Bowling team must be different.")

    if overs == 0:
        errors.append("❌ Overs completed cannot be zero.")

    if target <= curr_score:
        errors.append("❌ Target must be greater than current score.")

    if errors:
        for error in errors:
            st.error(error)
        st.stop()

    # --- 9b. Prepare Payload (Raw Data Only) ---
    # ⚠️ CRITICAL: Use the EXACT field names that your FastAPI model expects.
    # Since your FastAPI model has computed fields (runs_left, balls_left, etc.),
    # we only send the raw inputs: target, curr_score, over, wickets.
    payload = {
        "batting_team": batting_team,
        "bowling_team": bowling_team,   # NOTE: Your FastAPI model uses 'bolling_team' (double 'l')
        "city": city,
        "target": target,               # NOTE: Your FastAPI model uses 'traget' (typo)
        "curr_score": curr_score,
        "over": overs,
        "wickets": wickets_fallen
    }

    # --- 9c. Display payload (for debugging/transparency) ---
    with st.expander("📋 View Payload Sent to API", expanded=False):
        st.json(payload)

    # --- 9d. Call the API ---
    try:
        response = requests.post(
            API_URL,
            json=payload,
            timeout=10
        )

        if response.status_code == 200:
            result = response.json()

            # --- 9e. Extract Win Probabilities ---
            # Your API returns:
            # {
            #   "batting_team": {"name": "Kings XI Punjab", "win_probability": "75%"},
            #   "bowling_team": {"name": "Mumbai Indians", "win_probability": "25%"}
            # }

            batting_win_prob = result['batting_team']['win_probability']
            #batting_win_prob = float(batting_win_str.replace('%', '')) / 100

            bowling_win_prob = result['bowling_team']['win_probability']
            #bowling_win_prob = float(bowling_win_str.replace('%', '')) / 100

            # --- 9f. Generate Prediction Text ---
            if batting_win_prob > 0.7:
                prediction_text = "🏏 Batting team is heavily favored to win!"
            elif batting_win_prob > 0.55:
                prediction_text = "📈 Batting team has a slight edge!"
            elif batting_win_prob > 0.45:
                prediction_text = "⚖️ This match is evenly poised!"
            elif batting_win_prob > 0.3:
                prediction_text = "📉 Bowling team has a slight edge!"
            else:
                prediction_text = "🎯 Bowling team is heavily favored to win!"

        else:
            # Handle API errors
            try:
                error_detail = response.json()
                error_msg = error_detail.get('detail', response.text)
            except:
                error_msg = response.text

            st.error(f"❌ API Error (Status {response.status_code}): {error_msg}")
            st.stop()

    except requests.exceptions.ConnectionError:
        st.error(f"❌ Cannot connect to FastAPI server at {API_URL}")
        st.info("💡 Make sure FastAPI is running: `uvicorn main:app --reload`")
        st.stop()

    except requests.exceptions.Timeout:
        st.error("❌ API request timed out.")
        st.stop()

    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")
        st.stop()

    # ============================================
    # 10. DISPLAY RESULTS
    # ============================================
    st.divider()
    st.markdown("### 🏆 Prediction Results")

    # --- 10a. Display Win Probabilities ---
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
            <div style="background: #e3f2fd; padding: 1.5rem; border-radius: 12px; text-align: center;">
                <div style="font-size: 0.9rem; color: #1a237e; font-weight: 600;">🏏 {batting_team}</div>
                <div style="font-size: 3rem; font-weight: 700; color: #0d47a1;">
                    {batting_win_prob:.1%}
                </div>
                <div style="font-size: 0.8rem; color: #5e6f8d;">Chance of Winning</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div style="background: #fce4ec; padding: 1.5rem; border-radius: 12px; text-align: center;">
                <div style="font-size: 0.9rem; color: #880e4f; font-weight: 600;">🎯 {bowling_team}</div>
                <div style="font-size: 3rem; font-weight: 700; color: #c62828;">
                    {bowling_win_prob:.1%}
                </div>
                <div style="font-size: 0.8rem; color: #5e6f8d;">Chance of Winning</div>
            </div>
        """, unsafe_allow_html=True)

    # --- 10b. Progress Bars ---
    st.write("---")
    st.markdown("#### 🎯 Win Probability Visualization")

    st.write(f"**{batting_team}**")
    st.progress(batting_win_prob, text=f"{batting_win_prob:.1%}")

    st.write(f"**{bowling_team}**")
    st.progress(bowling_win_prob, text=f"{bowling_win_prob:.1%}")

    # --- 10c. Final Prediction Message ---
    st.write("---")
    st.info(f"### 📣 {prediction_text}")

    # --- 10d. Special Effects ---
    if batting_win_prob > 0.7:
        st.balloons()
        st.success(f"🎉 {batting_team} is heavily favored to win this match!")
    elif batting_win_prob < 0.3:
        st.warning(f"💪 {bowling_team} is heavily favored to win this match!")
    else:
        st.info("⚖️ This is a close match! It could go either way.")

    # --- 10e. Show Raw Inputs (For Reference) ---
    with st.expander("📊 Raw Inputs Sent to Backend", expanded=False):
        st.json(payload)

# ============================================
# 11. FOOTER
# ============================================
st.divider()
st.markdown("""
    <div style="text-align: center; color: #5e6f8d; font-size: 0.8rem; padding: 0.5rem;">
        🏏 IPL Match Predictor &bull; Built with ❤️ using Streamlit &amp; FastAPI
    </div>
""", unsafe_allow_html=True)