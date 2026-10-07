# DTIV design system — v0.1

The first official DTIV visual language is a light, high-contrast interface with one strong accent.

## Palette

- App background: `#F2F2F2`
- Surface / cards: `#FFFFFF`
- Sidebar: `#E6E6E6`
- Primary text: `#111111`
- Muted text: `#666666`
- Border: `#D0D0D0`
- Neon-red accent: `#FF1744`
- Soft selected background: `#FFE3EA`

## Typography

Native Windows typography is preferred so no font files need to be shipped:

1. Segoe UI Variable
2. Segoe UI
3. Arial fallback

Titles are bold and black. Body copy remains black or neutral gray; the accent is reserved for actions and selection rather than decorative text.

## Shapes

- Buttons: 8 px radius
- Inputs: 8 px radius
- Media cards: 11 px radius
- Library preview: 12 px radius

The interface should feel clean and editorial, not glossy. No gradients or heavy shadows.

## Selection

Neon red is the primary interaction signal. A selected Saved card receives a `3px #FF1744` border while keeping its white surface and black text. Keyboard focus also uses the same accent.

## Iconography

The DTIV product mark is a custom outline camera: rounded body, central lens and small flash point. It deliberately evokes photography / Instagram without copying the official Instagram app icon or gradient.

## Sidebar

The sidebar uses a slightly darker neutral gray than the content area. The active page uses a white surface plus a neon-red left rule. Navigation typography remains black.

## Buttons

- Primary: neon-red background with black text.
- Standard: white background, gray border, black text.
- Accent outline: white background with neon-red border.
- Destructive: kept restrained; neon-red border and soft-red hover rather than an additional color family.

## Status language

For v0.1, status differentiation remains primarily textual (`SAVED`, `ARCHIVED`, `QUEUED`, `FAILED`, etc.). This preserves the grayscale + red system. Additional status colors should only be introduced if later usability testing shows a real need.
