# Finds out what song/video is playing on the PC (Spotify, YouTube, VLC...).
# It reads the same info Windows shows in its little media popup.

from datetime import datetime, timezone

try:
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager
    from winrt.windows.storage.streams import DataReader
except ImportError:
    MediaManager = None  # winrt is only installed on Windows

# The album art of the current song (sent to the phone separately)
album_art = None
last_song = None


async def load_album_art(thumbnail):
    global album_art
    album_art = None
    if thumbnail is None:
        return

    try:
        stream = await thumbnail.open_read_async()
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(stream.size)

        data = bytearray(stream.size)
        reader.read_bytes(data)
        album_art = bytes(data)
    except Exception:
        album_art = None  # some apps don't share album art


async def get_now_playing():
    global last_song
    try:
        manager = await MediaManager.request_async()
        session = manager.get_current_session()
        if session is None:
            return None  # nothing is playing

        info = await session.try_get_media_properties_async()
        timeline = session.get_timeline_properties()
        playing = session.get_playback_info().playback_status == 4  # 4 means "playing"

        # Only download the album art when the song changes
        song = info.title + info.artist
        if song != last_song:
            last_song = song
            await load_album_art(info.thumbnail)

        # Apps only update the position every few seconds, so add the time since then
        position = timeline.position.total_seconds()
        duration = timeline.end_time.total_seconds()
        if playing:
            try:
                position += (datetime.now(timezone.utc) - timeline.last_updated_time).total_seconds()
            except Exception:
                pass
        position = min(position, duration)

        app = session.source_app_user_model_id.replace(".exe", "").split("!")[-1]

        return {
            "title": info.title,
            "artist": info.artist,
            "app": app,
            "playing": playing,
            "position_s": position,
            "duration_s": duration,
            "has_art": album_art is not None,
            "song_id": abs(hash(song)),
        }
    except Exception:
        return None  # not on Windows, or Windows didn't answer
