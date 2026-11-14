"""
Lightweight UI Toolkit for Arkanoid Deluxe: cached fonts & text, soft panels, buttons.
Text rendering is fully cached — no per-frame font lookups (perf & stability).

Fonts are bundled locally (fonts/DejaVuSans*.ttf) so the game looks identical
on every machine and never depends on system fonts. If the bundled files are
missing (e.g. a partial clone), it falls back to the system font stack.
"""
import os

import pygame
from settings import (
    PANEL_COLOR, PANEL_LIGHT, PANEL_DARK, EDGE_DARK, TEXT_PRIMARY,
    TEXT_MUTED, SHADOW_ALPHA, FONT_STACK, SCREEN_WIDTH, BG_TOP, ACCENT_AMBER,
)

# ---------------------------------------------------------------------------
# Font & text caching
# ---------------------------------------------------------------------------
_font_cache = {}
_text_cache = {}

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_LOCAL_FONTS = {
    False: os.path.join(_BASE_DIR, "fonts", "DejaVuSans.ttf"),
    True: os.path.join(_BASE_DIR, "fonts", "DejaVuSans-Bold.ttf"),
}


def get_font(size, bold=False):
    """Return a cached font. Bundled DejaVu first, system fallback second.
    Never raises for missing fonts."""
    key = (size, bold)
    font = _font_cache.get(key)
    if font is not None:
        return font
    try:
        font = pygame.font.Font(_LOCAL_FONTS[bold], size)
    except Exception:
        font = pygame.font.SysFont(FONT_STACK, size, bold=bold)
    _font_cache[key] = font
    return font


def get_text(text, size=18, bold=False, color=TEXT_PRIMARY):
    """Return a cached rendered text surface. Self-heals if the font module
    was torn down (e.g. after pygame.quit) and rendering is requested again."""
    key = (text, size, bold, color)
    surf = _text_cache.get(key)
    if surf is not None:
        return surf
    try:
        surf = get_font(size, bold).render(text, True, color)
    except pygame.error:
        _font_cache.clear()
        _text_cache.clear()
        pygame.font.init()
        surf = get_font(size, bold).render(text, True, color)
    if len(_text_cache) > 800:
        _text_cache.clear()
    _text_cache[key] = surf
    return surf


def draw_text(surface, text, x, y, size=18, bold=False, color=TEXT_PRIMARY, center=True):
    """Blit cached text. Returns the blitted rect."""
    surf = get_text(text, size, bold, color)
    if center:
        rect = surf.get_rect(center=(int(x), int(y)))
    else:
        rect = surf.get_rect(topleft=(int(x), int(y)))
    surface.blit(surf, rect)
    return rect


def render_text_uncached(text, size=18, bold=False, color=TEXT_PRIMARY):
    """Render a fresh text surface (safe to mutate with set_alpha). Self-heals
    if the font module was torn down and rendering is requested again."""
    try:
        return get_font(size, bold).render(text, True, color)
    except pygame.error:
        _font_cache.clear()
        _text_cache.clear()
        pygame.font.init()
        return get_font(size, bold).render(text, True, color)


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------
def color_mix(c1, c2, t):
    """Mix two colors; t=0 -> c1, t=1 -> c2."""
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def lighten(color, amount):
    """Lighten a color towards white (amount 0..1)."""
    return color_mix(color, (255, 255, 255), amount)


def darken(color, amount):
    """Darken a color towards black (amount 0..1)."""
    return color_mix(color, (0, 0, 0), amount)


def fade_to_bg(color, t):
    """Simulate alpha-fade on a dark background by mixing towards it (cheap, no alpha surfaces)."""
    return color_mix(color, BG_TOP, t)


# ---------------------------------------------------------------------------
# Panels & soft shadow
# ---------------------------------------------------------------------------
def draw_shadow(surface, rect, radius=10, offset=(2, 4)):
    """Blit a cached translucent shadow behind a rect."""
    key = (rect.w, rect.h, radius)
    shadow = _shadow_cache.get(key)
    if shadow is None:
        shadow = pygame.Surface((rect.w + 6, rect.h + 6), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, SHADOW_ALPHA), (3, 3, rect.w, rect.h), border_radius=radius)
        _shadow_cache[key] = shadow
    surface.blit(shadow, (rect.x - 3 + offset[0], rect.y - 3 + offset[1]))


_shadow_cache = {}


def draw_panel(surface, rect, body=PANEL_COLOR, border=EDGE_DARK, radius=10, shadow=True, border_w=1):
    """Draw a soft matte panel with optional shadow & border."""
    if shadow:
        draw_shadow(surface, rect, radius=radius)
    pygame.draw.rect(surface, body, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, width=border_w, border_radius=radius)


def draw_button(surface, rect, label, accent, selected=False, font_size=20):
    """Draw a matte button with hover/selected state. Returns True if selected state used."""
    is_sel = bool(selected)
    body = lighten(PANEL_COLOR, 0.07) if is_sel else PANEL_COLOR
    border = accent if is_sel else EDGE_DARK
    draw_panel(surface, rect, body=body, border=border, radius=9, shadow=True, border_w=2 if is_sel else 1)

    label_color = TEXT_PRIMARY if is_sel else TEXT_MUTED
    draw_text(surface, label, rect.centerx, rect.centery, size=font_size, bold=True, color=label_color)

    # Small accent tick on the left when selected
    if is_sel:
        tick_rect = pygame.Rect(rect.x + 10, rect.centery - 6, 4, 12)
        pygame.draw.rect(surface, accent, tick_rect, border_radius=2)
    return is_sel


class Button:
    """Simple clickable/keyboard-navigable menu button."""

    def __init__(self, rect, label_fn, action, accent=ACCENT_AMBER, font_size=20):
        self.rect = rect
        self.label_fn = label_fn          # callable -> localized label
        self.action = action              # callable invoked on activation
        self.accent = accent
        self.font_size = font_size

    def draw(self, surface, mouse_pos, selected=False):
        hovered = self.rect.collidepoint(mouse_pos)
        draw_button(surface, self.rect, self.label_fn(), self.accent,
                    selected=selected or hovered, font_size=self.font_size)

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def activate(self):
        self.action()


def draw_progress_bar(surface, rect, fraction, color):
    """Small horizontal progress bar (for power-up timers)."""
    pygame.draw.rect(surface, PANEL_DARK, rect, border_radius=2)
    w = int(rect.w * max(0.0, min(1.0, fraction)))
    if w > 0:
        pygame.draw.rect(surface, color, (rect.x, rect.y, w, rect.h), border_radius=2)
    pygame.draw.rect(surface, EDGE_DARK, rect, width=1, border_radius=2)
