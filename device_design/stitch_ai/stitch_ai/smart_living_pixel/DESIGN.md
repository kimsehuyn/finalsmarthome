---
name: Smart Living Pixel
colors:
  surface: '#f8f9fa'
  surface-dim: '#d9dadb'
  surface-bright: '#f8f9fa'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f4f5'
  surface-container: '#edeeef'
  surface-container-high: '#e7e8e9'
  surface-container-highest: '#e1e3e4'
  on-surface: '#191c1d'
  on-surface-variant: '#454652'
  inverse-surface: '#2e3132'
  inverse-on-surface: '#f0f1f2'
  outline: '#767683'
  outline-variant: '#c6c5d4'
  surface-tint: '#4c56af'
  primary: '#000666'
  on-primary: '#ffffff'
  primary-container: '#1a237e'
  on-primary-container: '#8690ee'
  inverse-primary: '#bdc2ff'
  secondary: '#006a60'
  on-secondary: '#ffffff'
  secondary-container: '#85f6e5'
  on-secondary-container: '#007166'
  tertiary: '#1f005d'
  on-tertiary: '#ffffff'
  tertiary-container: '#360094'
  on-tertiary-container: '#a084ff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e0e0ff'
  primary-fixed-dim: '#bdc2ff'
  on-primary-fixed: '#000767'
  on-primary-fixed-variant: '#343d96'
  secondary-fixed: '#85f6e5'
  secondary-fixed-dim: '#67d9c9'
  on-secondary-fixed: '#00201c'
  on-secondary-fixed-variant: '#005048'
  tertiary-fixed: '#e8deff'
  tertiary-fixed-dim: '#cdbdff'
  on-tertiary-fixed: '#20005f'
  on-tertiary-fixed-variant: '#4f00d0'
  background: '#f8f9fa'
  on-background: '#191c1d'
  surface-variant: '#e1e3e4'
typography:
  headline-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 36px
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 22px
    fontWeight: '600'
    lineHeight: 28px
  headline-lg-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
  body-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-pixel:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.5px
  button-text:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 20px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  card-padding: 20px
  section-gap: 24px
  inline-gap: 12px
  margin-mobile: 16px
  margin-tablet: 32px
---

## Brand & Style

This design system establishes a bridge between advanced automation and playful, human-centric interaction. The brand personality is **intelligent, approachable, and responsive**. It leverages the high-fidelity aesthetics of modern glassmorphism and deep-space gradients, contrasted with the charming, low-fidelity pixel-art character that serves as the AI core.

The visual style is a **Modern-Tactile Hybrid**. It uses soft, rounded surfaces and deep gradients to provide a premium "Smart Home" feel, while the pixel-art assistant provides a distinct, memorable identity that breaks the sterile corporate mold. The goal is to make the user feel empowered by technology rather than overwhelmed by it.

**Target Audience:** Modern homeowners and tech enthusiasts who value both cutting-edge automation and a personalized, friendly user experience.

## Colors

The palette is anchored by a sophisticated **Deep Navy** and **Teal** foundation, reflecting reliability and modern technology. 

- **Primary & Secondary:** Navy and Blue are used for core navigation and structural elements. Teal is the primary action and "active" state color.
- **AI Accent:** A vibrant Purple is reserved for the AI Assistant interface and special suggestions, creating a visual "spark" when the AI is active.
- **Surface:** The main background is a "Cool White" (#F8F9FA) to ensure the UI feels airy and clean, allowing cards to pop with subtle shadows.
- **Semantic Logic:** Status colors are strictly enforced for glanceability. Green for stability, Orange for caution, Red for immediate attention, and specific tints for environmental or utility updates (Rain/Parcel).

## Typography

This design system utilizes **Plus Jakarta Sans** for its friendly yet professional geometry, making it ideal for a smart home environment. 

- **Hierarchy:** Large titles use heavy weights for clear sectioning.
- **AI/Technical Labeling:** **JetBrains Mono** is introduced for technical data and labels associated with the AI assistant, echoing the pixel-art aesthetic and providing a clear functional distinction from standard UI text.
- **Readability:** Line heights are generous to prevent the interface from feeling cluttered, especially in data-heavy device lists.

## Layout & Spacing

The layout follows a **Fluid Responsive Grid** with a focus on thumb-friendly mobile interaction. 

- **Grid Model:** On mobile, a 4-column layout is used. On tablets and foldables, this expands to 8 or 12 columns.
- **Rhythm:** A base-8 spacing system is strictly followed. Components are separated by a 24px gap to maintain a sense of openness.
- **Safe Areas:** 16px horizontal margins are the minimum for mobile edges. Cards within the home dashboard utilize 20px internal padding to ensure content doesn't feel cramped against their high-radius corners.

## Elevation & Depth

Visual hierarchy is achieved through **Tonal Layering** and **Soft Ambient Shadows**.

- **Surface Levels:** 
  1. **Background:** Flat #F8F9FA.
  2. **Standard Cards:** White background with a very soft, diffused 10% opacity navy shadow (Y: 4, Blur: 12).
  3. **Active/Emphasis Cards:** Linear gradients (Navy to Teal) with an inner glow to simulate depth.
- **Glassmorphism:** The Bottom Navigation and Top App Bar use a backdrop-blur (20px) with 85% opacity to allow home dashboard colors to bleed through, creating a sense of continuity.
- **AI Assistant:** The central AI bubble uses a more pronounced elevation to signify its "over-the-UI" floating status.

## Shapes

The shape language is defined by **High-Radius Curvature**. 

- **Primary Cards:** Use a 24px corner radius to evoke a soft, friendly physical object feel.
- **Interactive Elements:** Buttons and input fields use a 16px radius, providing a slightly sharper look to distinguish them from structural containers.
- **Pixel Exception:** While the UI is rounded, the AI character and its associated iconography remain strictly pixelated (sharp 90-degree angles) to emphasize its digital-native identity.

## Components

### AI Assistant (Core Identity)
- **Visuals:** The OLED pixel cat is the focal point. It must remain monospaced/pixelated.
- **States:** 
  - *Normal:* Neutral, blinking.
  - *Active:* Glowing teal aura, playful expression.
  - *Alert:* Eyes change to orange/red exclamation marks.
- **Placement:** Anchored to the oversized central tab in the Bottom Navigation.

### Cards
- **Device Card:** Title at top-left, status icon at top-right, toggle/slider at bottom.
- **AI Suggestion Card:** Uses the Navy-Teal gradient background with white text and a Purple AI icon badge.

### Buttons
- **Primary:** Min-height 48px, Teal background, white text.
- **Secondary:** Transparent with a 1.5px Navy border.
- **FAB:** Circular, 56px, containing the pixel assistant icon for quick-command activation.

### Navigation
- **Top App Bar:** Left-aligned title in Headline-MD. Right side contains a "Connection Dot" (Status Green) next to the Notification bell.
- **Bottom Navigation:** 5-tab layout. The center "AI" tab is 20% larger than others, featuring a pill-shaped elevated background that breaks the top plane of the nav bar.

### Inputs & Controls
- **Sliders:** Thick track (8px) with a large, easy-to-grab thumb.
- **Toggles:** Use high-contrast states—Teal for "On", Neutral Gray for "Off".