from dotmap import DotMap
from datetime import datetime
import os
#from functools import reduce
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk
gi.require_version('Pango', '1.0')
from gi.repository import Pango
from . import util


def time(usecs):
    return datetime.fromtimestamp(usecs/1e9).isoformat()[-12:-7]  # min:sec


class Panel:

    def __init__(self, win, tabs, width, height):
        self.win = win
        self.max_width = width
        self.max_height = height/2

        self.desc = Pango.FontDescription(string='Ubuntu')
        self.layout = Gtk.Label().get_layout()

        self.labels = DotMap({'tracks': [], 'albs': [], 'sel_arts': [], 'sel_art': Gtk.Label()})

        self.panes = DotMap({
            "song": Gtk.FlowBox(selection_mode=0),  # NONE
            'info': Gtk.Grid(),
            'sep1': Gtk.HSeparator(),
            'sel_art': self.labels.sel_art,
            'albs': Gtk.Box(orientation=Gtk.Orientation.VERTICAL),
            'sep2': Gtk.HSeparator(),
            'tracks': Gtk.Box(orientation=Gtk.Orientation.VERTICAL),
            'sel_arts': Gtk.Box(orientation=Gtk.Orientation.VERTICAL),
            'arts': Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        })

        self.pack_start(tabs.arts, self.panes.sel_arts)
        self.pack_start(tabs.arts, self.panes.arts)

        css = Gtk.CssProvider()
        css.load_from_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "style.css"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        for k in ['sep1', 'sep2']:
            self.panes[k].get_style_context().add_class("pane-sep")

        self.panes.sep1.set_margin_top(15)

        for k in ["song", "info", "sep1", "sel_art"]:
            self.pack_start(tabs.player, self.panes[k])
        self.pack_start(tabs.player, self.framed(self.panes.albs))
        self.pack_start(tabs.player, self.panes.sep2)
        self.pack_start(tabs.player, self.framed(self.panes.tracks))

        for l in ['alb', 'track']:
            self.labels[l] = Gtk.Label()
            self.panes.song.add(self.labels[l])

        self.slider = Gtk.ProgressBar(show_text=True, hexpand=True, valign=Gtk.Align.CENTER)
        self.slider.set_text("0:00/0:00")
        for l in ['rate', 'vol']:
            self.labels[l] = Gtk.Label()
        self.write_label('rate', '– kbps')
        for col, widget in enumerate([self.slider, self.labels.rate, self.labels.vol]):
            cell = Gtk.Frame(hexpand=col == 0)
            cell.get_style_context().add_class("info-cell")
            cell.add(widget)
            self.panes.info.attach(cell, col, 0, 1, 1)
        #self.arts = None

    def set_active(self, kind, n, active):
        lbl = self.labels[kind][n]
        if lbl:
            ctx = lbl.get_style_context()
            ctx.add_class("active") if active else ctx.remove_class("active")

    def change_colors(self, kind, prev, curr):
        if prev != curr:
            self.set_active(kind, prev, False)

        self.set_active(kind, curr, True)

    @staticmethod
    def pack_start(container, item, flag=False):
        container.pack_start(item, flag, flag, 1)

    def write_label(self, kind, txt):
        # font_size = self.font_size[kind] # or self.font_size.info
        self.write(self.labels[kind], kind, txt, self.font_size[kind])

    def add_button(self, kind, txt, fun, n, active=False):
        lbl = Gtk.Label()
        # list of labels needed to change color by index
        try:
            self.labels[kind][n] = lbl
        except IndexError:
            self.labels[kind].append(lbl)

        self.write(lbl, kind, txt, Panel.font_size[kind])
        if active:
            lbl.get_style_context().add_class("active")
        btn = Gtk.Button()
        btn.connect("clicked", fun, n)
        btn.add(lbl)
        self.panes[kind].add(btn)

    def set_button(self, kind, txt, fun, n, active=False):
        lbl = Gtk.Label()
        # list of labels needed to change color by index
        try:
            self.labels[kind][n] = lbl
        except IndexError:
            self.labels[kind].append(lbl)

        lbl.get_style_context().add_class("lbl-" + kind)
        if active:
            lbl.get_style_context().add_class("active")
        lbl.modify_font(self.desc)
        lbl.set_markup(util.set_span(txt))
        size = lbl.get_layout().get_pixel_size()
        btn = Gtk.Button()
        btn.connect("clicked", fun, n)
        btn.add(lbl)
        # if kind == 'arts':
        #     self.arts.append(btn)

        btn.set_size_request(size[0], size[1])
        align = Gtk.Alignment()
        align.add(btn)
        return align, size[0]

    def add_buttons(self, kind, names, fun, played=None):
        self.desc.set_size(int(round(int(Panel.font_size[kind] * Pango.SCALE))))
        # if kind == 'arts':
        #     self.arts = []
        # else:
        self.clear(kind)

        n = 0
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        length = 0
        for name in names:
            (align, width) = self.set_button(kind, name, fun, n, n == played)
            n += 1
            length += width + 20
            if length >= self.max_width:
                self.pack_start(self.panes[kind], row)
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
                length = width

            self.pack_start(row, align)

        self.pack_start(self.panes[kind], row)
        self.win.show_all()

    def select_font(self, items):
        for s in range(*Panel.FONT_RANGE):
            self.desc.set_size(int(round(int(s) * Pango.SCALE)))
            self.layout.set_font_description(self.desc)
            width = height = 0
            for item in items:
                self.layout.set_markup(item.replace('&', '&amp;'))
                size = self.layout.get_pixel_size()
                width += size[0] + Panel.WIDTH_MARGIN
                if width > self.max_width:
                    height += size[1] + Panel.HEIGHT_MARGIN
                    if height >= self.max_height:
                        break
                    else:
                        width = size[0]

            if height < self.max_height:
                break

        Panel.font_size.tracks = Panel.font_size.albs = s

    #def show_artists(self):
        # if visible:
        #     self.clear('sel_arts')
        # [btn.set_sensitive(visible) for btn in self.arts]


    def clear(self, kind):
        [child.destroy() for child in self.panes[kind].get_children()]

    def update_slider(self, pos, duration):
        self.slider.set_fraction(pos / duration)
        self.slider.set_text("{}/{}".format(time(pos), time(duration)))

    def set_info(self, info):
        for key, val in info.items():
            for i in range(40, 10, -1):
                self.desc.set_size(int(round(int(i) * Pango.SCALE)))
                self.layout.set_font_description(self.desc)
                self.layout.set_markup(val)
                size = self.layout.get_pixel_size()
                if size[0] < 1024:
                    break

            self.labels[key].modify_font(self.desc)
            self.labels[key].get_style_context().add_class("lbl-" + key)
            self.labels[key].set_markup(util.set_span(val))

    @staticmethod
    def write(lbl, kind, txt, size):
        lbl.get_style_context().add_class("lbl-" + kind)
        lbl.set_markup(util.set_span(txt, size))

    @staticmethod
    def framed(pane):
        frame = Gtk.Frame()
        frame.add(pane)
        return frame

