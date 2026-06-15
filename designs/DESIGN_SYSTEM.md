---
name: Editorial Precision
colors:
  surface: '#faf8ff'
  surface-dim: '#d2d9f4'
  surface-bright: '#faf8ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f3ff'
  surface-container: '#eaedff'
  surface-container-high: '#e2e7ff'
  surface-container-highest: '#dae2fd'
  on-surface: '#131b2e'
  on-surface-variant: '#464555'
  inverse-surface: '#283044'
  inverse-on-surface: '#eef0ff'
  outline: '#777587'
  outline-variant: '#c7c4d8'
  surface-tint: '#4d44e3'
  primary: '#3525cd'
  on-primary: '#ffffff'
  primary-container: '#4f46e5'
  on-primary-container: '#dad7ff'
  inverse-primary: '#c3c0ff'
  secondary: '#4953bc'
  on-secondary: '#ffffff'
  secondary-container: '#8792fe'
  on-secondary-container: '#17228f'
  tertiary: '#7e3000'
  on-tertiary: '#ffffff'
  tertiary-container: '#a44100'
  on-tertiary-container: '#ffd2be'
  error: '#DC2626'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e2dfff'
  primary-fixed-dim: '#c3c0ff'
  on-primary-fixed: '#0f0069'
  on-primary-fixed-variant: '#3323cc'
  secondary-fixed: '#e0e0ff'
  secondary-fixed-dim: '#bdc2ff'
  on-secondary-fixed: '#000767'
  on-secondary-fixed-variant: '#2f3aa3'
  tertiary-fixed: '#ffdbcc'
  tertiary-fixed-dim: '#ffb695'
  on-tertiary-fixed: '#351000'
  on-tertiary-fixed-variant: '#7b2f00'
  background: '#faf8ff'
  on-background: '#131b2e'
  surface-variant: '#dae2fd'
  success: '#16A34A'
  warning: '#F59E0B'
  bg-light: '#FFFFFF'
  bg-muted-light: '#FAFAFA'
  border-light: '#E5E7EB'
  text-muted-light: '#475569'
  text-subtle-light: '#94A3B8'
  bg-dark: '#0A0A0B'
  bg-muted-dark: '#111114'
  border-dark: '#1F2128'
  text-dark: '#F4F4F5'
  text-muted-dark: '#A1A1AA'
  text-subtle-dark: '#71717A'
typography:
  display-lg:
    fontFamily: Geist Sans
    fontSize: 48px
    fontWeight: '600'
    lineHeight: '1.1'
    letterSpacing: -0.02em
  display-md:
    fontFamily: Geist Sans
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  display-md-mobile:
    fontFamily: Geist Sans
    fontSize: 28px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  heading-lg:
    fontFamily: Geist Sans
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.3'
    letterSpacing: -0.01em
  heading-md:
    fontFamily: Geist Sans
    fontSize: 20px
    fontWeight: '600'
    lineHeight: '1.4'
  heading-sm:
    fontFamily: Geist Sans
    fontSize: 18px
    fontWeight: '600'
    lineHeight: '1.4'
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.55'
  body-sm:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: '1.55'
  caption:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: '1.5'
  data-mono:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: '1'
    letterSpacing: -0.01em
  data-mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: '1'
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  base: 4px
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  xxl: 32px
  section: 48px
  container-max: 1440px
---

## Brand & Style

The design system embodies a premium, editorial authority tailored for a high-intent audience of professionals and builders. It rejects the "marketing fluff" of typical tech platforms in favor of a "Information-Dense Editorial" style—a mix of **Minimalism** and **Modern Corporate** aesthetics inspired by high-end developer tools and journalistic integrity.

The visual narrative is anchored in honesty and data density. It utilizes a "Linear-style" execution: sharp edges, disciplined grid structures, and a total absence of decorative illustrations or glassmorphism. The emotional response should be one of immediate trust, efficiency, and clarity. Every pixel serves a functional purpose, ensuring that the AI tools being discovered remain the focal point of the experience.

## Colors

This design system uses a highly restrained, functional color palette. The primary Indigo is reserved exclusively for interactive triggers and focus states, acting as a beacon of utility within a sea of neutral tones. 

The neutral palette is extensive to support deep information hierarchy. In both light and dark modes, the system relies on subtle shifts in background and border values to create separation rather than shadows. Semantic colors (Success, Warning, Error) are used sparingly, primarily for status badges and critical feedback, ensuring they retain their psychological impact.

## Typography

The typography system is built for scanning and technical precision. **Geist Sans** provides a sharp, modern display face with tight tracking for headlines. **Inter** handles the heavy lifting for body text, chosen for its exceptional legibility in dense layouts.

A unique pillar of this system is the use of **JetBrains Mono** for all data-driven elements, including slugs, scores, keyboard shortcuts, and dates. This monospaced inclusion signals the "honest, raw data" positioning of the platform. All display styles must strictly adhere to the -0.02em tracking to maintain the editorial "Linear" look.

## Layout & Spacing

The layout follows a strict **Fixed Grid** philosophy on desktop, centered within a 1440px container. It utilizes a 12-column rhythm with 24px gutters. For specialized views like onboarding or settings, the container narrows to 960px or 720px respectively to maintain readable line lengths.

Spacing is governed by a rigid 4px/8px baseline. Internal component spacing (padding within cards) should generally stay within the 12px-16px range to maintain density without feeling cluttered. Vertical rhythm between major content blocks should be consistent at 32px or 48px to allow for editorial breathing room.

## Elevation & Depth

This system prioritizes **Tonal Layers** and **Low-Contrast Outlines** over traditional shadows. Depth is communicated through surface color shifts (e.g., a `bg-muted` surface sitting on a `bg` canvas). 

Shadows are used only as functional elevation triggers:
- **Level 1 (Cards):** A very subtle `shadow-sm` to provide a slight lift from the background.
- **Level 2 (Overlays):** `shadow-md` for dropdowns, popovers, and modals to ensure they clear the content beneath.

Avoid all use of glassmorphism, background blurs, or heavy ambient glows. The interface should feel flat, physical, and structurally sound, like a high-quality print magazine.

## Shapes

The shape language is "Soft" yet disciplined. While the base roundedness is 8px for standard components, the system uses a tiered approach to radii to create a nested visual harmony:
- **4px:** Small elements like chips and tags.
- **8px:** Primary interactive elements like buttons and inputs.
- **12px:** Standard containers and tool cards.
- **16px:** Large structural panels and modals.
- **999px:** Reserved strictly for "Pill" shapes used in onboarding and role selection.

Borders are always 1px and solid, using the neutral border tokens. The only exception is a 2px indigo ring used for accessibility focus states.

## Components

**Buttons:** Default to an 8px radius. Primary buttons use the Indigo palette; secondary buttons use a subtle border and no fill. Use `150ms easeOut` for hover transitions, primarily involving a slight color shift or a discrete lift.

**Cards:** The centerpiece of the discovery experience. Use a 12px radius and a 1px neutral border. Tool cards should be data-dense, utilizing `body-sm` for descriptions and `data-mono` for metrics. Collection cards are the only exception allowed a subtle 6° indigo gradient.

**Chips & Badges:** Use a 4px radius. Status badges (Success/Warning/Error) must include both a semantic icon and text label for clarity. Generic tags use the neutral palette.

**Input Fields:** Sharp, 8px radius with 1px borders. Focus states must use a 2px Indigo ring. Use `text-subtle` for placeholders to maintain high contrast for user-entered data.

**Lists:** Utilize a "grid-like" editorial structure. Rows should have clear dividers and consistent vertical padding. Use JetBrains Mono for any numerical data or slugs within list items.

**Additional Components:**
- **AI Assistant Launcher:** A floating, high-elevation trigger using `shadow-md`.
- **Command Menu:** A centered modal (16px radius) for quick tool search, prioritizing keyboard-first navigation with monospaced shortcuts.