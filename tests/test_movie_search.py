"""Movie search must find anime films: no other surface can open them."""
import asyncio

from metadata_engine import tmdb


def test_movie_search_includes_anime_films(monkeypatch):
    persisted = []

    async def no_cache(*_args, **_kwargs):
        return None

    async def genres(*_args):
        return {}

    async def fetch(*_args, **_kwargs):
        return {"results": [
            {"id": 1, "title": "Anime film", "genre_ids": [16], "original_language": "ja", "poster_path": "/a.jpg"},
            {"id": 2, "title": "Film", "genre_ids": [18], "original_language": "en", "poster_path": "/b.jpg"},
            {"id": 3, "title": "No poster", "genre_ids": [], "original_language": "en"},
        ]}

    monkeypatch.setattr(tmdb, "get_cached_response", no_cache)
    monkeypatch.setattr(tmdb, "set_cached_response", no_cache)
    monkeypatch.setattr(tmdb, "fetch_tmdb_genre_map", genres)
    monkeypatch.setattr(tmdb, "fetch_with_retry", fetch)
    monkeypatch.setattr(tmdb, "_persist_discovered_movie", lambda item, _genres: persisted.append(item["id"]))

    results = asyncio.run(tmdb.fetch_tmdb_movie_search_results(None, "film"))

    assert [(r["tmdb_id"], r["kind"]) for r in results] == [(1, "movie"), (2, "movie")]
    assert persisted == [2]
