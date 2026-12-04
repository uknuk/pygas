#!/usr/bin/env python3

import sys
import time
import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "1"

import pygame

TEXT_FILE = '/home/bma/.rlast'
REFRESH_SECONDS = 5

pygame.init()

# --- Create full-screen-like borderless window ---
info = pygame.display.Info()
screen_width, screen_height = info.current_w, info.current_h

screen = pygame.display.set_mode(
    (screen_width, screen_height),
    pygame.NOFRAME
)


pygame.event.set_grab(True)         # force focus
pygame.mouse.set_visible(False)
pygame.key.set_repeat(0)

try:
    pygame.display.toggle_fullscreen()  # forces real focus on many WMs
except:
    pass

# Color per line
COLORS = [
    (180, 180, 120),
    (120, 170, 180),
    (180, 120, 120)
]

def read_text():
    if not os.path.exists(TEXT_FILE):
        return ["missing file", "", ""]
    with open(TEXT_FILE, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    lines = lines + [""] * (3 - len(lines))
    return lines[:2] + [lines[3]]

def render_text(lines):
    screen.fill((0, 0, 0))

    top_margin = screen_height * 0.25
    vertical_spacing = screen_height * 0.3

    for i, line in enumerate(lines):
        if not line.strip():
            continue

        # Auto-scale font so line fits horizontally
        font_size = 100
        font = pygame.font.SysFont(None, font_size)
        while font.size(line)[0] > screen_width * 0.8 and font_size > 10:
            font_size -= 5
            font = pygame.font.SysFont(None, font_size)

        color = COLORS[i % len(COLORS)]
        surf = font.render(line, True, color)
        rect = surf.get_rect(center=(screen_width // 2,
                                     int(top_margin + i * vertical_spacing)))
        screen.blit(surf, rect)

    pygame.display.flip()


def main():
    lines = read_text()
    render_text(lines)
    next_refresh = time.time() + REFRESH_SECONDS

    while True:
        # --- event handling ---
        for event in pygame.event.get():
            if event.type in (pygame.KEYDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                pygame.quit()
                sys.exit()

        # --- periodic file reload ---
        now = time.time()
        if now >= next_refresh:
            lines = read_text()
            render_text(lines)
            next_refresh = now + REFRESH_SECONDS

        pygame.time.wait(20)  # tiny delay to keep CPU low

main()

