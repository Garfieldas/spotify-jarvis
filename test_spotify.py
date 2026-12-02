from dotenv import load_dotenv
import os
from typing import Optional
import spotipy
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()
SPOTIFY_CLIENT_ID: Optional[str] = os.getenv("SPOTIFY_CLIENT_ID", None)
SPOTIFY_CLIENT_SECRET: Optional[str] = os.getenv("SPOTIFY_CLIENT_SECRET", None)
SPOTIFY_REDIRECT_URI: Optional[str] = os.getenv("SPOTIFY_REDIRECT_URI", None)

sp = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET,
    redirect_uri=SPOTIFY_REDIRECT_URI,
    scope="user-library-read user-read-playback-state user-modify-playback-state")
)

me = sp.current_user()
print(f"Logged in as: {me['display_name']} ({me['id']})")

print("Devices:")
for device in sp.devices()['devices']:
    status = "Active" if device['is_active'] else "Inactive"
    print(f"  - {device['name']} ({device['id']}) - {status}")