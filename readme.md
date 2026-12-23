# Between the Pages

## 1. Setup (once)
```
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install python-dotenv requests numpy
```
Needs Python 3.10 or newer.

## 2. Run the app
```
streamlit run app.py
```
Open `http://localhost:8501`. The app plays the saved music clips in `static/audio/ai/`.

## 3. Run with live music generation
Create a `.env` file in the project root containing `MUSICAPI_KEY=your-key-here`, then:
```
$env:LIVE_MUSIC="1"               # macOS/Linux: export LIVE_MUSIC=1
streamlit run app.py
```
When you click "Compose the score", the first block's music is generated live by musicapi.ai. This takes about 2 to 5 minutes, and the other blocks use the saved clips. Don't refresh while it waits.