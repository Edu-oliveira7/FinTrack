---
name: "FinTrack Design System"
description: "Dark-first institutional fintech design system for FinTrack, a simulated paper-trading brokerage platform in Brazilian Portuguese."
---

## Overview

FinTrack is a simulated investment and paper-trading platform built to feel like a calm, high-precision institutional brokerage—drawing inspiration from Linear's crisp structural discipline, Robinhood's approachable clarity, and TradingView's data density without visual noise.

The aesthetic is **Corporate / Modern Dark**: deep obsidian surfaces (`#0B0E14`) layered with elevated slate panels (`#12161F` and `#181D29`), razor-thin 1px borders, electric emerald (`#10E3A0`) for gains and primary actions, coral red (`#FF5C7A`) for losses, and soft violet (`#7C6CFF`) for secondary analytics and simulation accents. All copy is in Brazilian Portuguese (`pt-BR`), using `R$ 1.234,56` currency formatting and tabular monospaced figures.

### Do's and Don'ts

- **Do** use dark obsidian and slate surfaces (`#0B0E14`, `#12161F`, `#181D29`) as the default theme polarity across every screen.
- **Do** pair every semantic color (`success`, `error`, `warning`) with clear directional icons, `+`/`-` signs, or status text so color is never the sole indicator.
- **Do** apply `tabular-nums` and the `mono` font role to all prices, percentages, balances, quantities, and timestamps.
- **Don't** use pure `#000000` backgrounds, heavy drop shadows, neon glow blobs, or cluttered multi-colored gradients.
- **Don't** omit the `"SIMULADOR · dinheiro fictício"` badge in the application header.

## Colors

The palette is dark-first and engineered for long-session legibility. Neutral slate layers establish hierarchy without heavy shadows, while semantic emerald and coral red are reserved strictly for market direction, order states, and primary trade execution.

- **Primary (`#10E3A0`)**: Electric emerald for primary CTAs, active states, and positive market performance.
- **Secondary (`#7C6CFF`)**: Soft violet for secondary charts, simulation badges, and comparative metrics.
- **Surfaces**: `#0B0E14` base canvas, `#12161F` primary cards/sidebars, and `#181D29` elevated controls and hover states.
- **Semantic**: `#10E3A0` for gains/executed orders, `#FF5C7A` for losses/errors, `#FDBA5B` for pending orders and alerts.

```yaml
colors:
  background: "#0B0E14"
  on-background: "#F1F5F9"
  surface: "#12161F"
  on-surface: "#F1F5F9"
  surface-elevated: "#181D29"
  on-surface-elevated: "#F1F5F9"
  primary: "#10E3A0"
  on-primary: "#002114"
  primary-container: "#0B2920"
  on-primary-container: "#49FFB9"
  secondary: "#7C6CFF"
  on-secondary: "#0B0E14"
  secondary-container: "#1E1B3A"
  on-secondary-container: "#C6BFFF"
  muted: "#8A93A6"
  outline: "#232936"
  outline-strong: "#323A4B"
  success: "#10E3A0"
  on-success: "#002114"
  success-container: "#0B2920"
  on-success-container: "#49FFB9"
  error: "#FF5C7A"
  on-error: "#1F040A"
  error-container: "#2B141C"
  on-error-container: "#FF8DA1"
  warning: "#FDBA5B"
  on-warning: "#2A1800"
  warning-container: "#2B2112"
  on-warning-container: "#FFDDB5"
```

## Typography

**Inter** powers all interface navigation, labels, headings, and editorial copy for clean legibility at compact sizes. **JetBrains Mono** is used for all prices, ticker quotes, portfolio totals, percentages, and tabular data, ensuring vertical alignment across financial tables and live-updating tickers.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 40px
    fontWeight: 700
    lineHeight: 46px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.4px
  headline-md:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: -0.1px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.2px
  mono-lg:
    fontFamily: "JetBrains Mono"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.5px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 22px
    letterSpacing: -0.2px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  mono-xs:
    fontFamily: "JetBrains Mono"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0px
```

## Layout & Spacing

The application is desktop-first (`1440px` target canvas) with a collapsible `240px` left sidebar (`72px` collapsed) and a `64px` sticky top bar. Main content sits on a fluid 12-column CSS Grid with generous `20px`–`24px` gutters and `24px`–`32px` page padding. On tablet and mobile viewports, multi-column grids collapse cleanly to single-column stacks and the sidebar moves into a toggleable drawer.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 20px
  gutter-2xl: 24px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is achieved through tonal surface stepping (`#0B0E14` → `#12161F` → `#181D29`) paired with crisp `1px` low-contrast borders (`#232936`, approximating `rgba(255,255,255,0.06)`). Primary CTA buttons carry a subtle emerald ambient glow, while modals and dropdowns use a deeper backdrop scrim and a crisp elevated border rather than heavy drop shadows.

## Shapes

Cards, panels, and modals use generous `12px`–`16px` rounded corners (`rounded-md` and `rounded-lg`) to soften the technical data density. Inputs, segmented tabs, and buttons use `8px`–`12px`, while status pills, market badges, and ticker avatars use `9999px` (`rounded-full`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp, mechanical, and restrained—never bouncy or distracting. Hover states on table rows, cards, and buttons resolve in `120ms`, while modal overlays and drawer transitions decelerate smoothly over `200ms`. Only `transform`, `opacity`, and color properties animate.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

All interface copy is written in clear, direct **Brazilian Portuguese (`pt-BR`)**:

- **Tone**: Confident, objective, educational without being patronizing.
- **Capitalisation**: Sentence case for headings, labels, and buttons (`"Evolução do patrimônio"`, `"Confirmar ordem"`).
- **Currency & Numbers**: Brazilian format with `R$` prefix, dot for thousands, comma for decimals (`R$ 118.452,30`), and signed percentages (`+1,24%`, `-0,85%`).
- **Transparency**: Always reinforce that funds and trades are simulated (`"SIMULADOR · dinheiro fictício"`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Select** → `@components/select.html` — `select-native`, `select-custom`
- **Skeleton** → `@components/skeleton.html` — `skeleton-text`, `skeleton-card`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Toast** → `@components/toast.html` — `toast-success`
- **Tooltip** → `@components/tooltip.html` — `tooltip-standard`, `tooltip-dismissible`
