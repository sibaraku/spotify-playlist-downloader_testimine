from pathlib import Path

import pytest
from pydantic import ValidationError

from app.matching import rank_candidates, score_candidate
from app.pipeline import unique_path
from app.schemas import SpotifyTrack
from app.sources.base import Candidate
from app.spotify import parse_playlist_id
from app.utils import normalize_text, parse_duration_seconds, sanitize_filename, strip_feat


def test_normalize_text_removes_accents_and_punctuation():
    assert normalize_text("  Bjork - Jóga & Musique!  ") == "bjork joga and musique"


def test_strip_feat_removes_featured_artist():
    assert strip_feat("Tants (feat. Artist)") == "Tants"


def test_parse_duration_accepts_supported_formats():
    cases = [
        (213.0, 213.0),
        ("213", 213.0),
        ("3:33", 213.0),
        ("1:02:03", 3723.0),
    ]
    for raw, expected in cases:
        assert parse_duration_seconds(raw) == expected


def test_parse_duration_rejects_invalid_input():
    for raw in [None, "", "abc", "nan", "inf", -5]:
        assert parse_duration_seconds(raw) is None


def test_parse_playlist_id_accepts_spotify_url():
    url = "https://open.spotify.com/intl-et/playlist/37i9dQZF1DXcBWIGoYBM5M"
    assert parse_playlist_id(url) == "37i9dQZF1DXcBWIGoYBM5M"


def test_parse_playlist_id_rejects_text_without_playlist():
    assert parse_playlist_id("https://open.spotify.com/album/ABC123") is None


def test_sanitize_filename_handles_empty_and_invalid_characters():
    assert sanitize_filename("") == "untitled"
    assert sanitize_filename(' bad:name\\file?.mp3 ') == "badnamefile.mp3"


def test_spotify_track_rejects_negative_duration_and_position():
    with pytest.raises(ValidationError):
        SpotifyTrack(position=0, title="Test", artists="Artist", duration_ms=-1)


def test_score_candidate_rejects_none_candidate_input():
    track = SpotifyTrack(
        position=1,
        title="Signal",
        artists="Artist",
        album="Album",
        duration_ms=180000,
    )
    with pytest.raises(ValueError, match="candidate"):
        score_candidate(None, track)


def test_unique_path_adds_number_when_file_exists(tmp_path: Path):
    existing = tmp_path / "song.mp3"
    existing.write_bytes(b"test")

    result = unique_path(tmp_path, "song.mp3")

    assert result == tmp_path / "song (2).mp3"
