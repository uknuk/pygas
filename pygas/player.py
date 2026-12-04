import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib
import math
import os
from .view import View
import alsaaudio


class Player:
    def __init__(self, tracks):
        self.duration = 0
        self.bitrate = 0
        self.current_track = None
        Gst.init(None)
        self.bin = Gst.ElementFactory.make("playbin", "player")
        # Embedded thumbnail/cover-art images in m4a/mp4 are exposed by
        # GStreamer as a video stream. Routing video to fakesink not only
        # stops the popup window, it also removes the decode chain that
        # was posting a spurious "14 kbps" bitrate tag - so the plain
        # TAG-based reading below is reliable again without needing
        # GstPbutils.Discoverer as a workaround.
        self.bin.set_property(
            'video-sink', Gst.ElementFactory.make('fakesink', 'fake_video_sink')
        )
        self.bus = self.bin.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect('message', self.on_message)
        tracks.play_track = self.play
        self.tracks = tracks
        self.mixer = alsaaudio.Mixer()
        
    def on_message(self, _, msg):
        if msg.type == Gst.MessageType.TAG:
            tags = msg.parse_tag()
            success, rate = tags.get_uint('bitrate')
            if not success:
                success, rate = tags.get_uint('nominal-bitrate')
            if success and rate != self.bitrate:
                self.bitrate = rate
                View.panel.write_label('rate', "{} kbps".format(int(rate / 1e3)))
        if msg.type == Gst.MessageType.EOS:
            self.tracks.next()
        elif msg.type == Gst.MessageType.ERROR:
            err, debug = msg.parse_error()
            print(f"GStreamer error playing '{self.current_track}': {err}")
            if debug:
                print(f"Debug info: {debug}")
            self.stop()

    def play(self, track):
        self.stop()
        self.current_track = track
        # filename_to_uri percent-encodes spaces, '#', '%', unicode, etc.
        # correctly, unlike manual "file://" concatenation.
        self.bin.set_property('uri', Gst.filename_to_uri(track))
        self.bin.set_state(Gst.State.PLAYING)
        
        # Reset bitrate for new track; updated by the TAG handler above,
        # falling back to a file-size/duration estimate if the container
        # has no bitrate tag at all.
        self.bitrate = 0
        
        try:
            filesize = os.path.getsize(track)
            GLib.timeout_add(500, self.calculate_bitrate_from_file, filesize)
        except OSError:
            pass
    
    def calculate_bitrate_from_file(self, filesize):
        """Calculate bitrate from file size and duration if not available from tags"""
        # Only calculate if we don't have bitrate from tags
        if self.bitrate != 0:
            return False
            
        if self.duration == 0:
            success, duration = self.bin.query_duration(Gst.Format.TIME)
            if success:
                self.duration = duration
        
        if self.duration > 0:
            # bitrate = (filesize * 8) / (duration_in_seconds)
            # NOTE: this is an average over the whole file (includes
            # container/mux overhead), not the exact encoder-reported
            # bitrate, so it's labeled "~" to distinguish it from the
            # tag-based value shown in on_message().
            duration_sec = self.duration / Gst.SECOND
            bitrate_bps = (filesize * 8) / duration_sec
            self.bitrate = int(bitrate_bps)
            View.panel.write_label('rate', "~{} kbps".format(int(bitrate_bps / 1e3)))
            return False  # Done
        
        # Try again if duration not yet available
        return True

    def show_volume(self):
        View.panel.write_label('vol', "Vol {} %".format(int(self.mixer.getvolume()[0])))

    def update_position(self):
        self.show_volume()
        if not self.is_state(Gst.State.PLAYING):
            return True

        if self.duration == 0:
            self.duration = self.bin.query_duration(Gst.Format.TIME)[1]

        if self.duration != 0:
            View.panel.update_slider(self.bin.query_position(Gst.Format.TIME)[1], self.duration)

        return True

    def change_state(self):
        if self.is_state(Gst.State.PLAYING):
            self.bin.set_state(Gst.State.PAUSED)
        elif self.is_state(Gst.State.PAUSED):
            self.bin.set_state(Gst.State.PLAYING)

    def stop(self):
        self.bin.set_state(Gst.State.NULL)
        self.duration = 0

    def is_state(self, state):
        return self.bin.get_state(1000)[1] == state
