from fastapi import FastAPI
from fastapi.responses import JSONResponse
from user_input.pydantic_model_ipl import IPL
from modeling.predict import  prediction,model_version
import logging
from fastapi.middleware.cors import CORSMiddleware


app=FastAPI()
logger = logging.getLogger(__name__)

app = FastAPI(title="IPL Match prediction API")
app.add_middleware(CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500","http://localhost:5500","https://iplwinteamprediction-frontend.vercel.app"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"])
@app.get('/')
def home():
    return {'Message':"IPL Predction API"}

@app.get("/health")
def health():
    return {"status": "ok", "model_version": model_version}

@app.post('/predition')
def predict(data:IPL):
    input_data={'batting_team':data.batting_team,'bowling_team':data.bowling_team,'city':data.city,"left_runs":data.runs_left,"balls_left":data.balls_left,"wickets_left":data.wickets_left,"total_runs_x":data.target,"crr":data.crr,"rrr":data.rrr}
    result=prediction(input_data)
    loss_prob=result[0][0]
    win_prob=result[0][1]


    return  {
    'batting_team': {'name':data.batting_team,"win_probability":round(win_prob * 100)/100} ,
    'bowling_team': {"name":data.bowling_team,'win_probability':round(loss_prob * 100)/100}
}
