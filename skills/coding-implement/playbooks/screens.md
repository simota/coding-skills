<!-- coding:guidance -->
# Screens — when the change is something a person sees

A screen that works and looks unfinished is half built. The behaviour has tests
to hold it; the look has only the eye, so the look is decided before the markup
and checked on the rendered picture.

## Whose look it is

| The project has | The look comes from |
|---|---|
| A design, a mock or a Figma file for this screen | That. Match it, and report where it leaves a state undrawn |
| A design system, tokens or finished sibling screens | Those. Reuse the components and tokens; the new screen is recognisably the same product, as finished as its best sibling |
| Neither | You decide it, below, and name the choice in the report |

With nothing to follow, settle four things in a line each before any markup:
what the screen is for and the one thing seen first; a palette of named roles
taken from the product's subject; a type scale with a real step between title
and body; the one element a visitor would remember. A framework's default look
and the usual hero, three cards and a gradient are the absence of a decision.

## Build it finished

- **Hierarchy**: one focal point, one primary action. Size, weight and space
  carry the order; borders and shadows come last
- **Spacing and type** on one scale, edges on one grid, numbers aligned
- **Every state the data can reach**: empty, loading, error, long text, one
  item, many. Each is designed, not a bare sentence
- **Every control answers** hover, focus, press and disabled. Motion explains a
  change, and stops under reduced motion
- **Real content** at real length, in the product's language. No placeholder
  copy, and no invented figure, customer or quote
- **Graphics** are the project's own, or drawn as SVG in one style. An emoji is
  not an icon
- **The narrow layout is composed**, not only stacked
- **The floor**: text contrast 4.5:1, visible focus, labels on fields, targets
  a thumb can hit

Finish is craft inside the requested scope. It adds no section, feature or
dependency nobody asked for.

## Look at it

1. Run it and take pictures: wide and about 390px, each state, each theme
2. Look at the pictures before rereading the source. Fix what is clipped,
   misaligned, crowded, blank or generic
3. Put it beside its best sibling screen or the design. Name the three weakest
   places, make them look better, and take the pictures again
4. Report with the last pictures (evidence: `executed`). A look nobody rendered
   is `UNVERIFIED`
