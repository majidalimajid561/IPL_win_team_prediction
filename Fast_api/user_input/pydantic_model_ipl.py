from pydantic import BaseModel,Field,computed_field
from typing import Literal,Optional 


# --- Define valid teams and cities ---
team = Literal[
    'Sunrisers Hyderabad', 'Mumbai Indians', 'Royal Challengers Bangalore',
    'Kings XI Punjab', 'Rajasthan Royals', 'Kolkata Knight Riders',
    'Delhi Capitals', 'Chennai Super Kings']

city = Literal[
    'Chennai', 'Mumbai', 'Bangalore', 'Jaipur', 'Chandigarh',
    'Dharamsala', 'Mohali', 'Delhi', 'Kolkata', 'Centurion',
    'Hyderabad', 'Johannesburg', 'Kimberley', 'Pune', 'Ranchi',
    'Durban', 'Indore', 'Abu Dhabi', 'East London', 'Visakhapatnam',
    'Bloemfontein', 'Bengaluru', 'Cuttack', 'Ahmedabad', 'Cape Town',
    'Sharjah', 'Raipur', 'Port Elizabeth', 'Nagpur']

class IPL(BaseModel):

    # --- Raw Inputs (Sent by Streamlit) ---
    batting_team: team
    bowling_team: team
    city: city
    target:int= Field(..., description='Target score to chase')
    curr_score: int = Field(..., description='Current score of batting team')
    over: float = Field(..., description='Overs completed (e.g., 10.3)')
    wickets: int = Field(..., description='Wickets fallen so far (0-10)')

    # --- Computed Fields (Calculated by FastAPI) ---
    @computed_field
    @property
    def runs_left(self) -> int:
        return self.target - self.curr_score

    @computed_field
    @property
    def balls_left(self) -> int:
        return 120 - int(self.over * 6)

    @computed_field
    @property
    def wickets_left(self) -> int:
        return 10 - self.wickets

    @computed_field
    @property
    def crr(self) -> float:
        return round(self.curr_score / self.over, 2) if self.over > 0 else 0.0

    @computed_field
    @property
    def rrr(self) -> float:
        if self.balls_left > 0:
            return round((self.runs_left * 6) / self.balls_left, 2)
        return 0.0


