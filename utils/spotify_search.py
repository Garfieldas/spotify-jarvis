"""Finding the right song or artist on Spotify for what you said."""

import re
from difflib import SequenceMatcher
from typing import Optional

from .commands import Command
from .config import SearchParams, SpotifyConnection


def simplify(name: str) -> str:
    """Lowercase, no punctuation, no leading 'the', so names compare loosely."""
    name = re.sub(r"[^a-z0-9 ]", "", name.lower()).strip()
    return re.sub(r"^the ", "", name)


def similar(a: str, b: str) -> float:
    """How alike two names are, from 0 to 1."""
    return SequenceMatcher(None, simplify(a), simplify(b)).ratio()


def search_tracks(query: str) -> list:
    limit = SearchParams.get().results_per_search
    return SpotifyConnection.get().client.search(q=query, type="track", limit=limit)["tracks"]["items"]


def search_artist(query: str) -> Optional[dict]:
    items = SpotifyConnection.get().client.search(q=query, type="artist", limit=1)["artists"]["items"]
    return items[0] if items else None


def base_title(track: dict) -> str:
    """Track name without parts like ' - Live' or ' (Remastered)'."""
    return re.split(r" - | \(", track["name"])[0]


def is_other_version(track: dict, song: str) -> bool:
    """True for live/remix/etc. versions, unless you asked for that word."""
    name = track["name"].lower()
    words = SearchParams.get().version_words
    return any(re.search(rf"\b{word}\b", name) and word not in song for word in words)


def track_score(track: dict, song: str, artist: Optional[str]) -> Optional[float]:
    """Higher is a better match. None means it doesn't match at all."""
    params = SearchParams.get()
    score = similar(base_title(track), song)
    if score < params.min_similarity:
        return None
    if artist:
        artist_score = max(similar(a["name"], artist) for a in track["artists"])
        if artist_score < params.min_similarity:
            return None
        score += artist_score
    if is_other_version(track, song):
        score -= params.version_penalty
    return score


def best_track(tracks: list, song: str, artist: Optional[str] = None) -> Optional[dict]:
    scored = [(track_score(track, song, artist), track) for track in tracks]
    scored = [(score, track) for score, track in scored if score is not None]
    if not scored:
        return None
    return max(scored, key=lambda pair: pair[0])[1]


def find_song_by_artist(song: str, artist: str) -> Optional[dict]:
    candidates = search_tracks(f"track:{song} artist:{artist}") + search_tracks(f"{song} {artist}")
    return best_track(candidates, song, artist)


def find(cmd: Command) -> Optional[tuple[str, dict]]:
    """Returns ("track", track) or ("artist", artist), or None if nothing fits."""
    query = cmd.query or cmd.value

    if cmd.artist:
        track = find_song_by_artist(cmd.value, cmd.artist) or best_track(search_tracks(query), query)
        if track:
            return "track", track

    artist = search_artist(query)
    if artist and (cmd.prefer_artist or simplify(artist["name"]) == simplify(query)):
        return "artist", artist

    tracks = search_tracks(query)
    track = best_track(tracks, query) or (tracks[0] if tracks else None)
    if track:
        return "track", track
    if artist:
        return "artist", artist
    return None
