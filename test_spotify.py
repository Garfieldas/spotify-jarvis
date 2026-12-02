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

def test_spotify_connection():
    """Test the Spotify connection by retrieving the current user's profile and devices."""

    me = sp.current_user()
    print(f"Logged in as: {me['display_name']} ({me['id']})")

    print("Devices:")
    for device in sp.devices()['devices']:
        status = "Active" if device['is_active'] else "Inactive"
        print(f"  - {device['name']} ({device['id']}) - {status}")

def test_spotify_playback():
    """
    Test Spotify playback by playing a specific track and then pausing it."""

    devices = sp.devices()['devices']
    computer = next((device for device in devices if device['type'] == 'Computer'), None)

    if computer is None:
        print("No computer device found. Please ensure Spotify is running on your computer.")
        return

    results = sp.search(q='Bohemian Rhapsody', type='track', limit=1)
    track = results['tracks']['items'][0]
    print(f"Playing track: {track['name']} by {track['artists'][0]['name']}")
    sp.start_playback(device_id=computer['id'], uris=[track['uri']])


if __name__ == "__main__":
    test_spotify_connection()
    test_spotify_playback()