# CampusRule AI — Design System (`DESIGN.md`)

## 1. Brand & Design Direction

- **Product**: CampusRule AI
- **Design Style**: Premium minimalist AI-powered academic SaaS platform
- **Inspiration**: Perplexity (grounded answers & inline citations), NotebookLM (source-linked workspace & evidence panel), Linear (crisp typography, keyboard-first precision, restrained borders), Claude (calm, readable long-form prose), Vercel (clean surfaces, high-contrast clarity).
- **Identity Principle**: Maintain an original, scholarly, high-trust visual identity—calm, structured, and distraction-free so students, faculty, and researchers can verify every claim against primary source documents.

---

## 2. Color Palette & Semantic Tokens

### Core Brand & Surface Tokens

| Token | Light Mode | Dark Mode | Usage |
| :--- | :--- | :--- | :--- |
| `--color-primary` | `#4F46E5` | `#4F46E5` | Primary actions, active navigation states, focus rings, key links |
| `--color-accent` | `#14B8A6` | `#14B8A6` | Evidence highlights, active citation chips, verified source indicators |
| `--color-bg` | `#F8FAFC` | `#0B0F19` | Application canvas background |
| `--color-surface` | `#FFFFFF` | `#151B2B` | Cards, chat container, sidebar, PDF evidence panel |
| `--color-surface-elevated` | `#F1F5F9` | `#1E293B` | Hover states, subtle table headers, code/quote blocks |
| `--color-text-primary` | `#0F172A` | `#F8FAFC` | Headings, primary prose |
| `--color-text-secondary` | `#475569` | `#94A3B8` | Metadata, timestamps, secondary labels |
| `--color-border` | `#E2E8F0` | `#1E293B` | Hairline 1px dividers between workspace panes |

### Contrast & Theme Rules
- Support both **Light Mode** and **Dark Mode** via CSS variables and `class="dark"`.
- Maintain **WCAG 2.1 AA** contrast ratios: minimum `4.5:1` for body text and `3:1` for large text, icons, and interactive borders.
- Avoid dark-on-dark or low-contrast gray-on-gray text; verify `#14B8A6` text on light surfaces uses a darker accessible shade (e.g., `#0F766E`) for small text while reserving `#14B8A6` for highlights, badges, and dark-mode accents.

---

## 3. Typography

| Role | Font Family | Usage |
| :--- | :--- | :--- |
| **Headings** | `Manrope` | Page titles, section headers, document titles (`font-weight: 600–700`, tight tracking) |
| **Body Text** | `Inter` | Chat messages, UI controls, sidebar items, form labels (`15px–16px`, `line-height: 1.6` for long-form reading) |
| **Technical Info** | `JetBrains Mono` | Citation indices (`[1]`), page/section references (`p. 14`), token/chunk IDs, code blocks, tabular numbers |

---

## 4. Spacing, Layout & Iconography

### Spacing System
- Strict **4px / 8px** spacing scale (`4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`).
- Consistent pane padding (`16px`–`24px`) and generous reading measure (`max-width: 72ch`) in the chat stream.

### Iconography
- Use **`lucide-react`** exclusively for all interface icons (`16px`–`20px`, `strokeWidth={1.75}`).
- Never use emojis as UI or navigation icons.

### Responsive Workspace Architecture
- **Desktop (`>= 1024px`)**: Three-pane workspace:
  1. **Collapsible Navigation Sidebar** (conversations, uploaded rulebooks/syllabi/policies, theme toggle).
  2. **Primary Chat & Synthesis Pane** (grounded Q&A, markdown/tables, interactive citations).
  3. **Resizable PDF Evidence Panel** (drag handle to resize width, synchronized page view & citation highlights).
- **Tablet (`768px–1023px`)**: Collapsible overlay/drawer sidebar + split or toggleable Chat/PDF panel.
- **Mobile (`< 768px`)**: Single-column chat with bottom/tab switcher to jump to the PDF evidence viewer when a citation is tapped.

---

## 5. Core UI Components & States

1. **Collapsible Navigation Sidebar**: Smoothly collapses to an icon rail or hidden drawer with keyboard shortcut support and clear toggle button.
2. **Resizable PDF Evidence Panel**: Drag-to-resize splitter with keyboard accessibility (`role="separator"`), page jump controls, zoom controls, text selection layer, and bounding-box citation highlights.
3. **Interactive Citation Chips**: Inline monospace chips (e.g., `[1 · p. 12]`) styled with `--color-accent` cues. Clicking a chip opens the PDF panel (if closed), navigates to the cited page, and highlights the exact passage.
4. **Professional Chat Interface**: Clean message hierarchy distinguishing user queries from grounded AI responses, with copy/regenerate/source-inspect actions—every button must be functional.
5. **Markdown & Table Rendering**: Crisp GFM tables with horizontal scroll on narrow viewports, clean blockquotes, ordered/unordered lists, and syntax-highlighted code blocks.
6. **Skeleton Loading States**: Subtle, layout-matched skeletons during document indexing, retrieval, and PDF page rendering to prevent Cumulative Layout Shift (CLS).
7. **Elegant Empty States**: Purposeful, calm zero-data states guiding users to upload campus handbooks, syllabi, or policy PDFs or select an existing document—never populated with fake statistics or placeholder citations.
8. **Micro-Interactions**: Subtle, purposeful transitions (`150ms–220ms`, `cubic-bezier(0.22, 1, 0.36, 1)`) for panel collapse, citation focus, and message entry, strictly respecting `prefers-reduced-motion`.

---

## 6. Anti-Patterns (Strictly Avoid)

- Excessive gradients or multi-stop neon backgrounds
- Excessive glassmorphism / heavy backdrop blurs
- Neon glow effects
- Generic SaaS dashboard templates (KPI card grids, fake sparklines)
- Emoji-based interface icons
- Unnecessary or bouncy animations
- Inconsistent spacing or arbitrary pixel values
- Fake statistics, mock metrics, or fabricated citations
- Nonfunctional or decorative-only buttons
