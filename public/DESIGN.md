# PraanVayu Design System & Reference Analysis

This document records the design tokens, typography, surfaces, and motion dynamics extracted from the visual reference [Nouva](https://nouva-template.framer.website/) via Chrome DevTools and browser inspection, alongside the dark neumorphic system tailored for **PraanVayu**.

---

## 1. Reference Site Analysis (Nouva Template)

### Colors & Surfaces
- **Canvas / Page Background**: `#080c12` (deep obsidian / midnight-navy canvas with subtle grain/dark overlay).
- **Primary Card Surface**: `#0e131d` (`rgb(14, 19, 29)`) — used on bento cards, stacking cards, comparison blocks, testimonials, and footer.
- **Elevated / Secondary Inner Surface**: `#0f1520` and `#121926` (`rgb(18, 25, 38)`) — used on icon chips, mini-UI widgets, inner tracks, and badges.
- **Translucent Glass / Pill Fills**:
  - `rgba(255, 255, 255, 0.05)` (`#ffffff0d`)
  - `rgba(255, 255, 255, 0.08)`
  - `rgba(255, 255, 255, 0.12)`
- **Hairline Borders**:
  - Default borders: `1px solid rgba(255, 255, 255, 0.05)` (`#ffffff0d`)
  - Subtle dividers: `1px solid rgba(255, 255, 255, 0.03)`
  - Outline button border: `1px solid rgba(255, 255, 255, 0.5)`
- **Text Palette**:
  - Primary text: `#ffffff` and `#fafafa`
  - Muted / secondary text: `#99a0b0` (`rgb(153, 160, 176)`), `#ffffffb3` (70%), `#ffffff80` (50%)
  - Eyebrows: `#ffffffcc` (80%), `12px`, `font-weight: 500`, uppercase, `letter-spacing: 0.06em`
  - Primary CTA button text: `#0d0d0d` on solid white
- **Atmospheric Palette**:
  - The UI is strictly monochromatic dark slate + crisp white, contrasted against **moody twilight/dusk landscape horizons** (deep navy-indigo sky fading into warm sunset-amber glow `#e0a15a` / `#f59e0b`).
  - Gradient masks (`radial-gradient`, `linear-gradient`) smoothly dissolve landscape edges and testimonial grids into `#080c12`.

### Typography (Extracted Computed Styles)
- **Primary Font**: `"Onest"` (Google Fonts: weights 400, 500, 700), with fallback to `"Inter"`, sans-serif.
- **Display Serif Accent**: `"Instrument Serif"` (Google Fonts, italic) for emphasized phrases inside hero/section titles.
- **Exact Type Scale**:
  - **H1 (Hero Headline)**: `60px` (desktop), `48px` (tablet), `42px` (mobile); `font-weight: 400-500`; `line-height: 1.0em`; `letter-spacing: -0.04em`.
  - **H2 (Section Headings)**: `48px` (desktop), `38px` (mobile); `font-weight: 400-500`; `line-height: 1.05em`; `letter-spacing: -0.04em`.
  - **H3 (Stacking Titles & Big Stats)**: `36px` / `32px`; `font-weight: 400`; `line-height: 1.15em`; `letter-spacing: -0.04em`.
  - **H4 (Subheadings)**: `28px` / `23px`; `font-weight: 400`; `line-height: 1.3em`; `letter-spacing: -0.02em`.
  - **H5 (Small Card Titles)**: `20px`; `font-weight: 500`; `line-height: 1.3em`; `letter-spacing: -0.02em`.
  - **Body Large**: `18px`; `line-height: 1.4em`.
  - **Body Default**: `16px`; `line-height: 1.45em`.
  - **Buttons**: `15px`; `font-weight: 500`; `line-height: 1.5em`.
  - **Small / Meta**: `14px`; `line-height: 1.5em`.
  - **Eyebrow Tags**: `12px`; `font-weight: 500`; `text-transform: uppercase`; `letter-spacing: 0.06em`.

### Layout & Spacing
- **Container Max-Width**: `1120px` (standard inner container), `1200px` (outer wrapper), `1440px` (full-bleed viewport).
- **Section Padding**: `96px 40px` on desktop, `96px 24px` on mobile/tablet. Hero: `150px 40px 64px`.
- **Gaps**: `64px` between major section blocks, `24px` / `16px` between bento grid cards.
- **Border Radii**: `16px`–`24px` on cards, `12px` on inputs/buttons, `9999px` (full pill) on chips, badges, and segmented toggles.

---

## 2. PraanVayu Dark Neumorphic Design System

PraanVayu adopts Nouva's atmospheric dusk layout, two-tone typography, and bento rhythm, blended with the user's specific dark neumorphism specifications.

### CSS Custom Properties (`/frontend/css/tokens.css`)

```css
:root {
  /* Surfaces */
  --bg-canvas: #080C12;
  --bg-surface: #0E131D;
  --bg-surface-raised: #121926;
  --bg-surface-subtle: #0F1520;
  --bg-overlay: rgba(8, 12, 18, 0.85);

  /* Borders */
  --border-subtle: rgba(255, 255, 255, 0.06);
  --border-medium: rgba(255, 255, 255, 0.12);
  --border-focus: #E0A15A;

  /* Typography Colors */
  --text-primary: #FAF9F6;
  --text-secondary: #99A0B0;
  --text-muted: #6B7280;
  --text-inverse: #080C12;

  /* Accent - Warm Dusk Amber */
  --accent-amber: #E0A15A;
  --accent-amber-glow: rgba(224, 161, 90, 0.25);
  --accent-amber-subtle: rgba(224, 161, 90, 0.10);

  /* CPCB AQI Semantic Accents (used on badges & data indicators) */
  --aqi-good: #10B981;
  --aqi-satisfactory: #34D399;
  --aqi-moderate: #F59E0B;
  --aqi-poor: #F97316;
  --aqi-very-poor: #EF4444;
  --aqi-severe: #B91C1C;

  /* Neumorphic Shadows (Calibrated for dark background) */
  --shadow-raised: 10px 10px 24px #040609, -6px -6px 18px #151C2A;
  --shadow-raised-sm: 6px 6px 16px #040609, -4px -4px 12px #151C2A;
  --shadow-inset: inset 4px 4px 10px #040609, inset -3px -3px 8px #151C2A;
  --shadow-inset-sm: inset 2px 2px 6px #040609, inset -2px -2px 5px #151C2A;
  --shadow-amber-glow: 0 0 30px rgba(224, 161, 90, 0.20);

  /* Radii */
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 18px;
  --radius-xl: 24px;
  --radius-pill: 9999px;

  /* Fonts */
  --font-sans: 'Onest', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-serif: 'Instrument Serif', Georgia, serif;
}
```

### Components Specification
1. **Cards**:
   - Surface `--bg-surface`, border `1px solid var(--border-subtle)`, radius `var(--radius-xl)`.
   - Shadow: `var(--shadow-raised)`. On hover: subtle lift with amber rim glow.
2. **Buttons**:
   - Primary: Solid `--text-primary` or `--accent-amber` fill with dark text, radius `var(--radius-pill)` or `var(--radius-md)`.
   - Secondary / Ghost: Inset or outline border with translucent background.
   - Neumorphic toggle / action: Raised in unselected state; pressed inset (`var(--shadow-inset)`) with amber text when selected.
3. **Inputs**:
   - Deep inset shadow `var(--shadow-inset)`, border `1px solid var(--border-subtle)`, radius `var(--radius-md)`.
   - Focus state: Outline/ring `2px solid var(--accent-amber)`, shadow reinforced.
4. **Imagery & Atmosphere**:
   - Layered SVGs / optimized WebP images depicting hazy dusk skylines, thermal inversion smog layers glowing under amber twilight, and silhouetted buildings.

---

## 3. Implementation Plan by Step

- **Step 1: Reference Study & Design Documentation** (Completed in `DESIGN.md`).
- **Step 2: Foundations & Neumorphic Components**
  - Create `css/tokens.css`, `css/base.css`, `css/components.css`.
  - Implement reusable cards, buttons, inset inputs, segmented controls, chips, badges, and toggle switches.
  - Create temporary `component_showcase.html` to visually verify all components at 1440px and 390px.
- **Step 3: Landing Page (`index.html`)**
  - Build sticky floating nav, hero with two-tone headline and dusk parallax visual, live stats strip (calling `/api/aqi`), 3-step bento "How it works", 6-card feature bento grid, "Grounded not guessed" comparison block, "Ask anything" auto-scrolling marquee, FAQ accordion, final CTA and footer with disclaimer.
  - Wire `js/landing.js` and `js/motion.js`.
  - Verify at 1440px and 390px with screenshots, commit and push.
- **Step 4: Dashboard Input Panel (`dashboard.html`)**
  - Add `/dashboard` route in `main/main.py`.
  - Build centered raised neumorphic panel (max 760px).
  - Searchable city dropdown calling `/api/cities` with immediate live AQI readout.
  - Dynamic household members form (fetching `/api/member-rules`, canonical age bands, auto-numbering, condition toggles, under-5 toggle, add/remove limits).
  - Lifestyle segmented toggles and "Generate plan" button with staged progress loader.
  - Verify at 1440px and 390px with screenshots, commit and push.
- **Step 5: Plan Results Bento Grid**
  - Render results smoothly below the panel using `/api/plan` JSON response:
    - AQI hero card (AQI number, category, clean window, pollutants).
    - Household & member risk card.
    - Day plan timeline card.
    - Indoor action cards with impact estimates and confidence tags.
    - Sustainable swap cards.
    - Interactive what-if dose calculator (`/api/whatif`).
    - Community advisory generator (`/api/community-advisory`).
    - Warning signs and medical disclaimer.
  - Verify at 1440px and 390px with screenshots, commit and push.
- **Step 6: Expandable Chatbot**
  - Implement fixed 56px circular floating button in bottom-right.
  - Smooth morph/expand transition into 380x560px desktop panel / mobile sheet.
  - Message stream calling `/api/chat`, suggested question chips, enter to send, focus trapping, ESC to close.
  - Verify at 1440px and 390px with screenshots, commit and push.
- **Step 7: Polish, Responsive, Accessibility & Verification**
  - Prefers-reduced-motion, keyboard navigation, Lighthouse audits.
  - Verify full test suite (57 pytest tests) passes.
  - Final documentation update in `main/README.md`.
