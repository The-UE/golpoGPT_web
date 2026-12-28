# GolpoGPT 24M: Frontend Implementation Contract

You are the coding agent. Build the `Frontend/` app exactly as written here. This file is the only design source of truth.

**Stack:** Python · Streamlit 1.68+ · `st.echarts_chart` · existing FastAPI backend (REST + NDJSON).

---

## 0. How to read this contract

**Words.** MUST and MUST NOT are absolute. There are no optional features unless a rule says "only if the audit shows X".

**When two things conflict**, the higher item wins:
1. What the existing backend really does.
2. What the installed Streamlit version really supports.
3. This file.
4. Existing frontend code.

**Screen references.** Appendix A at the end of this file holds seven HTML mockups. Match their layout and look. Where mockup and text differ, the text wins. Their story, token, ID and probability values are sample data: never hardcode them. Do not paste mockup HTML into the app; rebuild it with Streamlit calls.

**When something is unsupported:** do not render the control. Add one line to the final report under "Not built". Never fake data, a button, or a success message.

**Stop and ask the user only if:** `Frontend/` or the backend source is missing, or there is no login endpoint. For everything else, follow this file and continue.

**Forbidden**
- React, Vue, Next.js, Tailwind, any second UI framework.
- Any backend change (routes, schemas, auth, database, generation logic).
- `unsafe_allow_html`, `st.components.v1`, `use_container_width`, injected JavaScript.
- Emoji as icons. Use `:material/name:` only.
- New runtime dependencies beyond `streamlit` and `requests`.
- Particles, glassmorphism, background images, decorative charts, card grids.
- MLflow or monitoring tools.

**Allowed HTML:** `st.html()` for (a) `<style>` blocks, (b) token chips, (c) the status pill. Pass every dynamic string through `html.escape()`.

**API check.** Before using any Streamlit call named here, run `python -c "import streamlit as st; help(st.NAME)"` and match the real signature.

---

## 1. Design concept: "Lantern night"

*Golpo* means story. The identity is a **hurricane lantern (হারিকেন)**, the light a story is told by during a power cut, plus a **মাত্রা (matra)**, the top line of Bangla script, which the wordmark hangs from.

The mood is a quiet room at night: near-black ink, warm paper-colored text, one flame-gold light on the thing you can act on.

### 1.1 Color roles (never break these)

| Color | Meaning | Used for |
|---|---|---|
| Night navy | The room | Backgrounds |
| Flame gold | **You can act here** | Primary button, focus ring, active nav, selected token, selected chart bar |
| Lantern red | **Brand, stop, danger** | Logo art, Stop, Delete, errors |
| Cream | Reading | Text in dark mode |

MUST NOT use red for a primary button. MUST NOT use gold as a decorative text color.

### 1.2 Theme tokens (copy exactly into `utils/theme_tokens.py`)

| Token | Dark | Light | Use |
|---|---|---|---|
| `canvas` | `#0B0E17` | `#FFFBF2` | Main background |
| `sidebar` | `#080A11` | `#FBF3E0` | Sidebar |
| `surface` | `#121624` | `#FBF1D9` | Composer, panels, popovers |
| `surface_hover` | `#1A1F30` | `#F5E8C8` | Hover |
| `surface_active` | `#222839` | `#FFE7B0` | Active nav, current chat |
| `border` | `#232A3D` | `#E4D6B2` | Dividers, control borders |
| `text` | `#F5F1E8` | `#14213D` | Headings, prose |
| `text_2` | `#B4B9C8` | `#46506A` | Labels, metadata |
| `text_3` | `#8A90A2` | `#5C667D` | Placeholders |
| `accent` | `#FFB627` | `#855300` | Links, icons, focus, indicators |
| `action_bg` | `#FFB627` | `#14213D` | Primary button fill |
| `action_text` | `#14213D` | `#FFF4DC` | Primary button label |
| `danger` | `#FF7568` | `#B42A20` | Stop, delete, error |
| `info` | `#6CB6FF` | `#155EA8` | Generating |
| `success` | `#4ADE9A` | `#146C3C` | Finished |
| `stopped` | `#FF9F5A` | `#9A4207` | Stopped |

Logo art only (never themed): lantern red `#E5483B`, glass `#FFB627`, flame `#FFF8E1`, tile `#14213D`.

### 1.3 The only two signature effects

1. **Lantern glow** (dark theme only): on the auth scene `linear-gradient(#0A1122, #17264A)` with a soft gold halo around the lantern.
2. **No boxes or accent edges:** separate content with space. Use a 1px `border` line only between list rows. Fields and the composer are filled `surface` with no border.

No other gradients, glows, or shadows. Popovers and dialogs keep Streamlit's default shadow.

### 1.4 Type

| Role | Family |
|---|---|
| Page titles, landing question, auth heading (`h1`–`h3`) | **Baloo Da 2** 600/700 |
| UI, labels, story prose | **Geist** 400/500/600 |
| Token strings, IDs, probabilities, counters, chart labels | **Geist Mono** 400/500/600 |

| Element | Size / weight / line height |
|---|---|
| Page title | 28px / 600 / 1.3 (chat title 24px) |
| Landing question | 26px / 600 / 1.3 |
| Section heading | 18px / 600 / 1.35 |
| Story prose | 18px / 400 / 1.8, max width `68ch` |
| Body and controls | 14px / 400 / 1.45 |
| Sidebar item | 13.5px / 500 / 1.4 |
| Token chip | 13px / 500 / 1.5 |
| Caption, group header | 12px / 500 / 1.4 |

Use `font-variant-numeric: tabular-nums` on all numbers. No all-caps labels.

### 1.5 Geometry

- Spacing scale: 4, 8, 12, 16, 20, 24, 32, 40, 48px. No other values.
- Buttons: pill shape (radius 999px), no border, height 40px. Primary: `action_bg` fill, no trailing icon. Secondary: `surface` fill. Tertiary: text only.
- Radius: rows 8px; inputs 12px; bubble 16px; composer and auth scene 24px; token chips 6px; chart bars 4px.
- Borders: 1px `border`. Never nest one bordered box inside another.
- Motion: 180ms `cubic-bezier(.4,0,.2,1)`. Under `prefers-reduced-motion: reduce`, set all transitions and animations to none.

### 1.6 Brand assets

The user supplies `icon.svg`, `logo_dark.svg`, `logo_light.svg`. Copy them byte for byte into `Frontend/assets/`. MUST NOT redraw, recolor, optimize, or regenerate them. If any is missing, stop and ask.

| File | Size | Used in |
|---|---|---|
| `icon.svg` | 32×32 | `page_icon`, collapsed rail |
| `logo_dark.svg` | 209×44 | Dark theme |
| `logo_light.svg` | 209×44 | Light theme |

Render: auth card `width=209`; sidebar `width=150`. The logo already contains "24M", so MUST NOT add a badge beside it. In text, write the product name as `GolpoGPT 24M`.

---

### 1.7 Layout

- Signed-in content is one centered column, max width 720px, 40px top, 24px between blocks.
- No page header bar, subtitles, or footer.
- One primary button per view, plus New Chat in the sidebar.

---

## 2. Build steps

Do the phases in order. Do not start a phase until the previous "Done when" passes.

### Phase 0: Audit (no code changes)

1. Read every file in `Frontend/`.
2. Read all backend routes and Pydantic schemas.
3. Record installed versions of Python, Streamlit, requests.
4. Write `Frontend/AUDIT.md` with this table, filled from code, never guessed:

| Question | Answer |
|---|---|
| Path, method, body, response for: register, login, current user, logout | |
| Same for: list, get, create, rename, delete, archive conversation | |
| Same for: generate (stream), tokenize, model info, health | |
| Exact NDJSON event types and fields | |
| Is one stream event equal to one token? | |
| May the opening line be empty? (schema minimum length) | |
| Range and default of temperature, top-k, max tokens, seed | |
| Are step probabilities stored? Which fields (token, ID, prob, rank)? | |
| Does the server keep partial text if the client disconnects? | |
| Which existing frontend modules already work and will be kept? | |

**Done when:** every row has an answer or the words "not supported".

### Phase 1: Config and assets

`Frontend/.streamlit/config.toml`:

```toml
[theme]
base = "dark"
font = "Geist:https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap"
headingFont = "'Baloo Da 2':https://fonts.googleapis.com/css2?family=Baloo+Da+2:wght@600;700&display=swap"
codeFont = "'Geist Mono':https://fonts.googleapis.com/css2?family=Geist+Mono:wght@400;500;600&display=swap"
baseRadius = "8px"

[theme.dark]
primaryColor = "#FFB627"
backgroundColor = "#0B0E17"
secondaryBackgroundColor = "#121624"
textColor = "#F5F1E8"
borderColor = "#232A3D"

[theme.dark.sidebar]
backgroundColor = "#080A11"

[theme.light]
primaryColor = "#14213D"
backgroundColor = "#FFFBF2"
secondaryBackgroundColor = "#FBF1D9"
textColor = "#14213D"
borderColor = "#E4D6B2"

[theme.light.sidebar]
backgroundColor = "#FBF3E0"
```

Theme rules:
- Read the active theme with `st.context.theme.type` (`"light"` or `"dark"`; treat `None` as dark).
- The user switches theme in Streamlit's own app menu. MUST NOT hide that menu.
- Run the app and check that dark is the default AND the menu still offers light with the colors above. If `base = "dark"` prevents that, delete the `base` line, accept the system default, and report it.

**Done when:** both themes show the exact hex values and all three fonts load.

### Phase 2: Files

Keep working existing files. Create only what is missing.

#### Frontend folder organization

```text
Frontend/
├── app.py              # entry point: page setup, state, styles, login check, routing
├── AUDIT.md            # backend facts, written before any code changes
├── .streamlit/
│   └── config.toml     # theme colors and fonts
├── assets/             # icon.svg, logo_dark.svg, logo_light.svg
├── app_pages/          # one file per screen
│   ├── login.py, register.py
│   ├── chat.py
│   ├── token_inspector.py, generation_timeline.py
│   └── model_info.py, settings.py
├── components/         # reusable UI
│   ├── styles.py, shell.py, sidebar.py, auth_shell.py
│   ├── composer.py, chat_message.py, dialogs.py
│   ├── generation_settings.py, status_pill.py
│   └── token_blocks.py, prediction_bars.py, info_rows.py
├── services/           # backend calls: api.py, auth.py, conversation.py
├── state/              # session.py, preferences.py
├── utils/              # theme_tokens.py, formatting.py
└── tests/
    └── test_utils.py
```

- **Pages** only compose components. No CSS or HTTP requests.
- **Services** talk to the FastAPI backend and never import components.
- **State** is initialized only by `init_state()` in `state/session.py`.
- **Colors** live only in `utils/theme_tokens.py` and `.streamlit/config.toml`.
- **Shell:** `components/shell.py` draws the page title and its one action.
- Public functions have type hints.

`theme_tokens.py` MUST define a frozen dataclass `Palette` (fields named as in 1.2), constants `DARK` and `LIGHT`, the token palette from section 4, the status map from section 5, and `get_palette() -> Palette`.

### Phase 3: State

`state/session.py` has one function, `init_state()`, called at the top of `app.py`. No other file calls `setdefault`.

| Key | Type | Default |
|---|---|---|
| `access_token` | str or None | None |
| `current_user` | dict or None | None |
| `sidebar_collapsed` | bool | False |
| `active_conversation_id` | id or None | None |
| `composer_mode` | `"free"` / `"custom"` | `"free"` |
| `generation_status` | section 5 state | `"idle"` |
| `partial_story` | str | `""` |
| `generation_settings` | dict | backend defaults |
| `show_space_markers` | bool | True |
| `archived_ids` | set | empty |
| `timeline_step` | int | 1 |
| `timeline_playing` | bool | False |
| `timeline_speed` | `"0.5×"` / `"1×"` / `"2×"` | `"1×"` |

Streamlit drops a widget's state when its page is not rendered. Therefore keep lasting values in the keys above and copy widget values into them with `on_change`.

Logout MUST call the logout endpoint if one exists, clear all session state and private caches, then `st.rerun()`.

### Phase 4: Services

- One `requests.Session` via `@st.cache_resource`. Base URL from existing config. Timeouts: connect 5s, read 30s, stream read 120s.
- Bearer token only in the `Authorization` header. Never log or display it.
- Page files never call `requests`.
- Raise one `ApiError(user_message, status_code)`; pages show `user_message`.
- Cache: health 15s; model info 300s; tokenize 300s, `max_entries=64`; conversations 60s, `max_entries=64`, keyed by a SHA-256 of the token (pass the raw token as an underscore-prefixed, unhashed argument).
- Clear conversation caches after create, rename, delete, generate, stop, logout.

Stream handling (required shape):

```python
st.session_state.partial_story = ""
st.session_state.generation_status = "generating"
response = open_stream(payload)          # requests, stream=True
try:
    for event in iter_ndjson(response):  # tolerate blank and unterminated last line
        st.session_state.partial_story += text_of(event)  # field from AUDIT.md
        output.text(st.session_state.partial_story)
    st.session_state.generation_status = "completed"
except (ApiError, ValueError, requests.RequestException):
    st.session_state.generation_status = "error"
finally:
    response.close()
```

At the top of the Chats page: if `generation_status == "generating"`, no stream is running, so set it to `"stopped"`.

**Done when:** each service function has run once against the real backend.

### Phase 5: Global styles and shell

`app.py` order: `st.set_page_config(page_title="GolpoGPT 24M", page_icon="assets/icon.svg", layout="wide")` → `init_state()` → `inject_styles()` → auth gate → `st.navigation(pages, position="hidden")` → sidebar (signed in only) → `page.run()`.

| URL path | File | Signed in | Content max width |
|---|---|---|---|
| `login` | `login.py` | No | 340px |
| `register` | `register.py` | No | 340px |
| `chat` | `chat.py` | Yes (default) | 720px |
| `tokens` | `token_inspector.py` | Yes | 720px |
| `timeline` | `generation_timeline.py` | Yes | 720px |
| `model` | `model_info.py` | Yes | 720px |
| `settings` | `settings.py` | Yes | 720px |

A signed-out visit to a signed-in page shows Log in. A 401 from any request logs out and shows: `Your session ended. Log in again.`

Each page wraps its content in `st.container(key="page_<name>")`; CSS sets `max-width` and `margin-inline:auto` on `.st-key-page_<name>`.

`components/styles.py` builds ONE `<style>` string from the palette and calls `st.html` once per run. Style only `.st-key-*` wrappers and `data-testid` selectors you have confirmed in browser DevTools. It MUST include:
- Primary buttons, including form submit buttons: `action_bg` fill, `action_text` label.
- `:focus-visible`: `outline: 2px solid <accent>; outline-offset: 2px`.
- Token chip classes, status pill, glow, reduced motion.

### Page title

`components/shell.py` has `page_header(title, action=None)`: a title row with at most one action on the right. Call it first on every signed-in page. There is no footer. Server status (`Online` / `Offline`, only if the health endpoint works) sits in the sidebar account row. Log in and Register show the logo inside the scene.

**Done when:** an empty version of every page routes correctly in both themes.

### Phase 6: Sidebar

Render with `with st.sidebar:` in exactly this order:

1. Row: logo (`st.image`, width 150) and a collapse button `:material/left_panel_close:`, `help="Collapse sidebar"`.
2. `st.button("New Chat", icon=":material/add:", type="primary", width="stretch", shortcut="Mod+K")`. If Streamlit rejects or warns about this shortcut, remove `shortcut` and report it. No hand-written shortcut hint.
3. Nav links without group captions: `Chats` (`chat_bubble`), `Tokens` (`data_object`), `Timeline` (`timeline`), `Model` (`account_tree`).
4. `st.text_input("Search conversations", placeholder="Search", label_visibility="collapsed")`.
5. History (next item).
6. `st.container(key="history")`: groups, then `Archived`.
7. `st.container(key="account")`: `Settings` button, initial avatar, username, email, Logout button (`logout`, `help="Log out"`).

Date groups use the viewer's time zone (`st.context.timezone`) and `updated_at`, else `created_at`:

| Group | Age in calendar days |
|---|---|
| Today | 0 |
| Yesterday | 1 |
| Previous 7 Days | 2 to 7 |
| Older | 8 or more |

Hide empty groups. Search is a case-insensitive substring match on titles.

Conversation row: title button (one line, ellipsis) plus `st.menu_button` with `:material/more_horiz:` and options `Rename`, `Archive (this session)`, `Delete`. Archived rows offer `Unarchive`, `Delete`. If the backend has real archiving, use it and label the option `Archive`. Menu is visible on hover, on `:focus-within`, and always on touch (`@media (hover: none)`).

Current row and current nav item: a solid `surface_active` background only. No side bar, side border, inset shadow, or glow.

Sizes: expanded 232px; collapsed rail 68px. Collapsing is custom: the button toggles `sidebar_collapsed`, and CSS sets the sidebar width. In the rail show only: icon.svg, expand button (`left_panel_open`), New Chat icon, four page icons, Settings, Logout, each with `help`. Do not render search or history in the rail. Hide Streamlit's own collapse button at widths ≥ 768px only.

The sidebar is a flex column. Only `history` scrolls (`flex:1; min-height:0; overflow-y:auto`). `account` stays at the bottom. At `max-height:640px`, the whole sidebar scrolls instead.

Below 768px: ignore `sidebar_collapsed`, use Streamlit's native drawer, width `min(276px, 85vw)`, keep the native open/close buttons. Check whether the drawer closes after navigation; if it does not and no native API closes it, report it.

Dialogs (`st.dialog`):

| Dialog | Content |
|---|---|
| `Rename conversation` | Input `Conversation title` (prefilled, not empty) · `Save name` · `Cancel` |
| `Delete this conversation?` | `This conversation will be permanently deleted. This can't be undone.` · `Delete conversation` (danger) · `Keep conversation` |

**Done when:** collapse persists across pages and every menu action calls the real API.

### Phase 7: Log in and Register

No sidebar, header, or footer. Two columns:

- **Left, 45%, the scene** (`key="auth_scene"`): 16px margin, 24px radius, glow from 1.3, logo at top, the lantern from `icon.svg` without its tile centered, then `The power is out.` / `Tell me a story.` (36px Baloo Da 2, both lines `text`).
- **Right, the form**, 340px wide, centered: heading (32px), `st.form` with collapsed labels (still set) and a full-width primary submit, then the switch link. No segmented page switch.

Under 768px hide the scene and keep the form.

| | Log in | Register |
|---|---|---|
| Heading | `Welcome back` | `Create your account` |
| Fields (label / placeholder) | `Email or username` / `Enter your email or username`; `Password` / `Enter your password` | `Username` / `Choose a username`; `Email` / `you@example.com`; `Password` / `Create a password`; `Confirm password` / `Enter your password again` |
| Submit | `Log in` | `Create account` |
| Spinner | `Signing in...` | `Creating account...` |
| Switch | `New here?` `Create an account` | `Already have an account?` `Log in` |

Errors, shown under the form with field errors under the field:
- Empty field: `This field is required.`
- Bad credentials: `That email/username and password combination was not recognized.`
- Mismatch: `Passwords do not match.`
- Bad email: `Enter a valid email address.`
- Account exists: `An account with these details already exists.`
- Network: `We couldn't reach the server. Check your connection and try again.`

Success after registering: go to Log in with `Your account is ready. You can now log in.` Keep typed values after a failure. No password-reset link.

### Phase 8: Chats

**There is one composer: `st.chat_input` inside `st.bottom`, in both empty and active states.** No separate Generate button.

```python
with st.bottom:
    render_composer_toolbar()   # mode, custom fields, sampling popover
    prompt = st.chat_input(placeholder, key="composer", submit_mode="stop")
```

`submit_mode="stop"` turns the send button into Stop, only for runs started by this input. So every generation MUST start from this input. MUST NOT add a second Stop button.

Toolbar, left to right:
1. `st.segmented_control`: `Free opening` | `Custom story`.
2. Only in custom mode: `st.popover("Story details")` with `Theme` (`e.g. courage, friendship`), `Style` (`e.g. whimsical, mysterious`), `Topic` (`e.g. a hidden garden`).
3. `st.popover` whose label is the live summary, format `0.8 · K40 · 128`, with the controls from Phase 12, section B.

Hide any field the backend does not accept. Clicking the selected mode again MUST NOT leave the mode empty.

**Empty state** (no active conversation, no picture supplied), inside `key="empty_hero"`, vertically centered: lantern art 96px, heading, composer (inline, not in `st.bottom`, in this state only), then the starters in three equal columns.

- `What story shall we begin?` centered.
- Three secondary buttons: `A map with no destination`, `The library after midnight`, `A message from the future`. A click only writes the text into `st.session_state["composer"]` through `on_click`. It MUST NOT submit.
- Placeholder: `Write the first line of your story...`
- An empty prompt cannot be submitted.

**Thread state:**
- Title row: conversation title left, status pill right.
- One column, no side panel.
- User turn: right-aligned `surface_active` bubble.
- Story turn: plain prose on the canvas, rules from 1.4. No panel, no drop cap.
- One metadata caption under the story, only with known values: theme, style, topic, token count.
- Render story text so that it is never interpreted as Markdown or HTML (`st.text` with wrapping CSS).
- Placeholder: `Continue the story...` only if the backend continues a conversation. Otherwise `Start another story...`.

**Actions under each completed or stopped story** (tertiary buttons):

| Action | Exact behavior |
|---|---|
| Copy | `st.popover` containing `st.code(text, language=None, wrap_lines=True)` (built-in copy icon) and `st.download_button("Download .txt")` |
| Regenerate | Writes the original prompt into `composer`. Caption: `Press send to generate a new version.` Deletes nothing. |
| View predictions | Set the selected message, `st.switch_page` to timeline. Hidden if no stored predictions. |
| View tokens | Set the selected message, `st.switch_page` to tokens |

**During streaming:** update only the story placeholder. Show `Generating · n / max` only if one event equals one token; otherwise `Generating`.

**Stopped:** keep partial text visible. Show `Generation stopped.` Add `The text above has been saved.` only if a fresh conversation fetch contains it.

**Error:** `Generation couldn't be completed.` with `Retry` (puts the prompt back into `composer`) and `Dismiss`. Keep prompt and partial text.

**Done when:** send, stream, Stop, error, and reload have each been tried against the real backend.

### Phase 9: Token Visualizer

1. `page_header("Token Visualizer")`.
2. `st.segmented_control`: `Your text` | `Generated story`.
3. Your text: `st.form` with `st.text_area("Text to inspect", height=96, placeholder="Paste or write text to inspect its tokens...")` and `Tokenize`.
4. Generated story: `st.selectbox` of real saved stories (320px). If none: `No saved stories yet.`
5. One unboxed block: header `{N} tokens` (`1 token`) left and `st.toggle("Show space markers")` right; colored token chips; `Token IDs`; matching ID chips; `Copy IDs` popover with `st.code(", ".join(ids), language=None)`.

States: `Enter text above to see how GolpoGPT tokenizes it.` · `Tokenizing...` · `Add some text to tokenize.` · `No tokens were returned for this text.` · `We couldn't tokenize this text. Try again.`

Use the tokenize endpoint from AUDIT.md. Show exactly the returned strings and IDs. Wrap the block in `@st.fragment`.

### Phase 10: Prediction Timeline

If no stored predictions: show `No prediction data is available for this story.` and stop.

Selectors: chat (title-row action); story (240px) only if the chat has more than one; `{N} steps` on the right.

Body: one column, top to bottom.

**Token strip:** chips for steps 1..current, current one selected; `max-height:160px; overflow:auto`.

**Below the strip:**
1. `Play`/`Pause` (`play_arrow`/`pause`), Restart (`replay`), Previous (`skip_previous`), Next (`skip_next`), speed control `0.5×` `1×` `2×`. Icon buttons have `help`.
2. `st.slider("Step", 1, M, key="timeline_step")`. If M = 1, hide the slider.
3. `Step {N} of {M}` · token chip · `{p:.2f}%` · `Rank #{K}` · add `· sampled` if K > 1. Omit any value the backend lacks.
4. Chart.

Playback rules:
- Load all steps once. **Zero API calls during playback or scrubbing.**
- Intervals: 0.5× = 1.6s, 1× = 0.8s, 2× = 0.4s.
- Wrap the body with `st.fragment(body, run_every=interval if playing else None)()`. After Play, Pause, or speed change call `st.rerun()` so the interval updates.
- Change `timeline_step` only in `on_click` callbacks or before the slider is created.
- A tick advances only if at least 90% of the interval has passed since the last change.
- Stop at step M and set `timeline_playing=False`. Play at step M restarts at 1.
- Disable Previous at 1 and Next at M.

Chart (`components/prediction_bars.py`):

```python
# rows: up to 10 candidates, highest first: {"label", "prob" (0..1), "rank", "chosen"}
# If the chosen token is not among them, it REPLACES the 10th row and keeps its true rank.
data = [{
    "value": round(r["prob"] * 100, 2),
    "name": f'Rank {r["rank"]}: {r["label"]}',
    "itemStyle": {
        "color": p.accent if r["chosen"] else p.text_3,
        "borderColor": p.text, "borderWidth": 1.5 if r["chosen"] else 0,
        "borderRadius": 4,
    },
} for r in rows]
cats = [{"value": r["label"], "textStyle": {
    "color": p.accent if r["chosen"] else p.text_2,
    "fontWeight": 700 if r["chosen"] else 400}} for r in rows]

options = {
    "grid": {"left": 8, "right": 64, "top": 8, "bottom": 8, "containLabel": True},
    "xAxis": {"type": "value", "max": 100, "show": False},
    "yAxis": {"type": "category", "inverse": True, "data": cats,
              "axisLine": {"show": False}, "axisTick": {"show": False},
              "axisLabel": {"fontFamily": "Geist Mono", "fontSize": 13}},
    "series": [{"type": "bar", "barWidth": 18, "data": data,
                "showBackground": True,
                "backgroundStyle": {"color": p.surface_hover, "borderRadius": 4},
                "label": {"show": True, "position": "right", "formatter": "{c}%",
                          "color": p.text, "fontFamily": "Geist Mono"}}],
    "tooltip": {"trigger": "item", "formatter": "{b}<br/>{c}%"},
    "animationDurationUpdate": 260, "animationEasingUpdate": "cubicOut",
}
st.echarts_chart(options, height=380, key="prediction_bars")
```

Title above chart: `Next-token candidates`. Probabilities are the model's real values; MUST NOT renormalize. Escape token strings and show whitespace with the markers from section 4. Below the chart write: `Chosen token “X” at Y%.`

### Phase 11: Model Explorer

Title row: `Model Explorer` with `Refresh` (clears health and model caches, reruns). The sidebar status shows `Online · CUDA`, `Online · CPU`, `Online` (device unknown), or `Offline`.

First four equal figures without boxes (value 44px Baloo Da 2 in `text`, label below): `Parameters`, `Layers`, `Attention heads`, `Context tokens`. Then a horizontal-rule list (label left, value right) with the other rows.

| Row | Expected |
|---|---|
| Parameters | 24.4M |
| Layers and heads | 12 layers, 6 heads |
| Embedding size | 384 |
| Vocabulary | 8,192 (byte-level BPE) |
| Context length | 512 tokens |
| Dropout and FFN expansion | 0.1 and 4 |
| Dataset | SimpleStories |
| Best validation loss | 1.8493 |

Display the API's value. If the API has no field for a row, show the expected value only if it is in the project's config file; otherwise `Not available`. If API and table disagree, show the API value and report it. No charts.

### Phase 12: Settings

One column in this order: B (generation defaults), C (token display), A (appearance). No panels.

**A. Appearance.** `Appearance` · `Choose Light or Dark from the menu at the top right: ⋮, then Settings.` Verify this menu path in the running app and correct the text if it differs. If the repo already has a working in-app theme switch, keep it and label it `Dark` | `Light`. MUST NOT write a new theme hack.

**B. Generation defaults.** Heading with tertiary `Reset defaults`. Ranges and defaults come from AUDIT.md.

| Control | Widget | Helper text |
|---|---|---|
| Temperature | slider, step 0.05 | `Controls how varied the next-token choices can be.` |
| Top-K | number input | `Limits sampling to the K most likely next tokens.` |
| Max tokens | number input | `Sets the maximum number of new tokens to generate.` |
| Record probabilities | toggle | `Stores next-token candidates so you can inspect them later.` |
| Stop at story end | toggle | `Stops at the end-of-story token.` |
| Fixed seed | toggle + number input | `Use the same seed to repeat a result.` |

Omit unsupported controls. After reset: `st.toast("Generation defaults restored.")`.

**C. Token display.** Toggle `Show space markers (·)` · `Make spaces, line breaks, and tabs visible in token views.` Shared with Phase 9 through `show_space_markers`.

Settings last for the session only. Do not claim otherwise.

---

## 3. Shared component contracts

| Function | Inputs | Output |
|---|---|---|
| `status_pill(status, detail=None)` | state, optional real detail | icon + label + detail |
| `token_sequence(tokens, ids=None, selected=None, markers=True)` | backend strings and IDs | escaped chips, optional ID row |
| `sampling_controls()` | reads/writes `generation_settings` | used by popover and Settings |
| `story_display(text, meta, status, actions)` | only supported actions | prose + captions + buttons |
| `prediction_bars(rows)` | real candidates | chart and text summary |

## 4. Token chips

Color = `position % 8` (0-based). Same in both screens. Color means position only.

| Slot | Dark bg / fg | Light bg / fg |
|---|---|---|
| 0 gold | `#3A2E12` / `#FFDF9A` | `#FFEDBE` / `#5C3A00` |
| 1 red | `#3F2027` / `#FFC9C3` | `#FDE0DC` / `#7E1E17` |
| 2 blue | `#172F50` / `#C3E0FF` | `#DDEBFA` / `#12427A` |
| 3 teal | `#113638` / `#B5EFEA` | `#D9F1EE` / `#0B4A47` |
| 4 orange | `#402912` / `#FFD3AE` | `#FCE4CF` / `#73330A` |
| 5 green | `#16382A` / `#BDF2D3` | `#DDF3E4` / `#0F4D2D` |
| 6 violet | `#2D2752` / `#DBD3FF` | `#EAE5FB` / `#3E2B86` |
| 7 rose | `#3B1F38` / `#FFCBEA` | `#FAE2F0` / `#741B53` |
| `<\|endoftext\|>` | `#5A1F24` / `#FFF4DC` | `#B42A20` / `#FFF8E1` |
| Selected | `#FFB627` / `#14213D` + `✓` | `#14213D` / `#FFF4DC` + `✓` |

Chips: inline-block, Geist Mono, padding 4px 8px, gap 4px, `white-space: pre-wrap`, `overflow-wrap: anywhere`. Markers on: space `·`, newline `↵`, tab `⇥`. Markers off: replace spaces with non-breaking spaces. Never trim a token.

## 5. Generation status

| State | Label | Icon | Color |
|---|---|---|---|
| `idle` | Ready | `radio_button_unchecked` | `text_2` |
| `generating` | Generating | `autorenew` | `info` |
| `stopped` | Stopped | `stop_circle` | `stopped` |
| `completed` | Finished · N tokens | `check_circle` | `success` |
| `error` | Error | `error` | `danger` |

Omit `· N tokens` if the count is unknown. Color is never the only signal. Render the icon with `st.badge` or `st.markdown(":material/…:")`; Material names do not work inside `st.html`.

## 6. Responsive and accessibility

| Width | Behavior |
|---|---|
| ≥1280px | Widths from Phase 5 |
| 768–1279px | Same layout, 24px side padding |
| <768px | Drawer, columns stack, 16px side padding |
| ≤420px | 12px side padding, action rows wrap |

- Every input has a label (collapsed labels still set). Every icon button has `help`.
- All actions work by keyboard with visible focus.
- No horizontal page scroll at 360px.

## 7. Shared copy

- Backend offline: `GolpoGPT is unavailable right now. Check that the backend is running and try again.`
- Load failure: `We couldn't load this information. Try again.`
- Empty history: `Your conversations will appear here.`
- Empty search: `No conversations found.`

Say saved, deleted, or updated only after the API confirms it. Never show tracebacks.

---

## 8. Final verification and report

**Automated** (`tests/test_utils.py`): date grouping boundaries (0, 1, 2, 7, 8 days); `position % 8`; status map; payload building; chosen token outside Top 10; HTML escaping of `<script>`, spaces, newlines. Also:
- `python -m compileall Frontend`
- existing test suite
- `grep -rnE "unsafe_allow_html|use_container_width|components\.v1" Frontend --include=*.py` returns nothing
- every icon name exists in `streamlit.material_icon_names.ALL_MATERIAL_ICONS`

**Manual**, every page in both themes at 1440px, 1024px, 390px:
- [ ] Colors match 1.2; gold only marks actions and selection; red only brand, stop, danger.
- [ ] Logo matches the theme and is never stretched.
- [ ] Sidebar collapse, search, groups, rename, archive, delete work.
- [ ] Stop keeps partial text.
- [ ] Token strings and IDs match the API response exactly.
- [ ] Timeline: chips, telemetry, chart, slider stay in step; no requests during playback.
- [ ] No dead controls.

If you cannot run a browser, say so and list these as unverified.

**Report** with exactly these headings: `Files changed` · `Built` · `Not built (and why)` · `Tests run (with output)` · `Unverified` · `Differences from this contract`.

---

## Appendix A. Screen mockups

Each is a 1280×800 dark-theme reference. Fonts: Baloo Da 2, Geist, Geist Mono. The logo and lantern are stand-ins: use the supplied SVG files. The sidebar is shown once, in Chats.

### Log in

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><div style="display:flex;flex-direction:column;gap:24px;width:576px;margin:16px;padding:40px;border-radius:24px;background:linear-gradient(#0A1122,#17264A);box-sizing:border-box"><div style="font-family:'Baloo Da 2',sans-serif;font-size:22px;font-weight:700;border-top:3px solid #F5F1E8;line-height:1.2;align-self:flex-start">golpo<span style="color:#FF7568">gpt</span></div><div style="width:88px;height:120px;border:12px solid #E5483B;border-radius:48px 48px 12px 12px;background:#FFB627;box-shadow:0 0 160px 72px rgba(255,182,39,.2);margin:auto"></div><div style="font-family:'Baloo Da 2',sans-serif;font-size:36px;font-weight:600;line-height:1.3">The power is out.<br>Tell me a story.</div></div><div style="display:flex;flex-direction:column;gap:16px;width:340px;margin:auto"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:32px;font-weight:600;line-height:1.3">Welcome back</h1><input aria-label="Email or username" placeholder="Email or username" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><input aria-label="Password" placeholder="Password" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;height:48px">Log in</button><span style="color:#9AA0B4;text-align:center">New here? Create an account</span></div></div>
```

### Register

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><div style="display:flex;flex-direction:column;gap:24px;width:576px;margin:16px;padding:40px;border-radius:24px;background:linear-gradient(#0A1122,#17264A);box-sizing:border-box"><div style="font-family:'Baloo Da 2',sans-serif;font-size:22px;font-weight:700;border-top:3px solid #F5F1E8;line-height:1.2;align-self:flex-start">golpo<span style="color:#FF7568">gpt</span></div><div style="width:88px;height:120px;border:12px solid #E5483B;border-radius:48px 48px 12px 12px;background:#FFB627;box-shadow:0 0 160px 72px rgba(255,182,39,.2);margin:auto"></div><div style="font-family:'Baloo Da 2',sans-serif;font-size:36px;font-weight:600;line-height:1.3">The power is out.<br>Tell me a story.</div></div><div style="display:flex;flex-direction:column;gap:16px;width:340px;margin:auto"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:32px;font-weight:600;line-height:1.3">Create your account</h1><input aria-label="Username" placeholder="Username" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><input aria-label="Email" placeholder="Email" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><input aria-label="Password" placeholder="Password" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><input aria-label="Confirm password" placeholder="Confirm password" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;height:48px">Create account</button><span style="color:#9AA0B4;text-align:center">Already have an account? Log in</span></div></div>
```

### Chats

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><div style="display:flex;flex-direction:column;gap:4px;width:232px;flex:none;padding:16px 12px;box-sizing:border-box;background:#080A11"><div style="padding:8px 12px 16px"><div style="font-family:'Baloo Da 2',sans-serif;font-size:22px;font-weight:700;border-top:3px solid #F5F1E8;line-height:1.2;align-self:flex-start">golpo<span style="color:#FF7568">gpt</span></div></div><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;">+ New Chat</button><div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;color:#F5F1E8;background:#121624"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 5h16v11H9l-5 4z"/></svg>Chats</div><div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;color:#9AA0B4;background:transparent"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M9 4H7v6l-3 2 3 2v6h2m6-16h2v6l3 2-3 2v6h-2"/></svg>Tokens</div><div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;color:#9AA0B4;background:transparent"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 17l5-6 4 3 7-8"/></svg>Timeline</div><div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;color:#9AA0B4;background:transparent"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 3l9 5-9 5-9-5zm-9 10l9 5 9-5"/></svg>Model</div><input aria-label="Search conversations" placeholder="Search" style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;height:36px;margin-top:16px"><span style="color:#9AA0B4;padding:8px 12px;color:#F5F1E8">The library after midnight</span><span style="color:#9AA0B4;padding:4px 12px">A map with no destination</span><span style="color:#9AA0B4;padding:4px 12px">A message from the future</span><div style="display:flex;flex-direction:column;gap:4px;margin-top:auto"><div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;color:#9AA0B4;background:transparent"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 7h10m4 0h2M4 17h4m4 0h8M14 4v6M8 14v6"/></svg>Settings</div><div style="display:flex;align-items:center;gap:8px;padding:8px 12px"><span style="color:#4ADE9A">●</span><span style="color:#9AA0B4;">sourav · Online</span><span style="color:#9AA0B4;margin-left:auto">Log out</span></div></div></div><div style="display:flex;flex-direction:column;gap:24px;width:720px;margin:0 auto;padding:40px 0;min-height:0"><div style="display:flex;align-items:center;gap:12px;"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:24px;font-weight:600;line-height:1.3">The library after midnight</h1><span style="color:#9AA0B4;margin-left:auto">✓ Finished</span></div><div style="align-self:flex-end;background:#121624;padding:12px 16px;border-radius:16px">Write about a library after midnight.</div><p style="margin:0;font-size:18px;line-height:1.8">When the clock struck twelve, a small book on the top shelf began to glow. Mina held her breath and reached for it. Inside, the first page was empty, waiting for her name.<br><br>“I have been keeping your story,” the book whispered. “Would you like to hear how it starts?”</p><span style="color:#9AA0B4;font-size:12px">courage · whimsical · 58 tokens</span><div style="display:flex;align-items:center;gap:4px;margin-left:-16px"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">Copy</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">Regenerate</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">View predictions</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">View tokens</button></div><div style="display:flex;flex-direction:column;gap:8px;margin-top:auto;background:#121624;border-radius:24px;padding:12px"><input aria-label="Message" placeholder="Continue the story..." style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;background:transparent"><div style="display:flex;align-items:center;gap:12px;"><div style="display:flex;align-items:center;gap:4px;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;height:32px">Free opening</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;height:32px">Custom story</button></div><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;margin-left:auto">0.8 · K40 · 128</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;width:40px;padding:0">↑</button></div></div></div></div>
```

### Token Visualizer

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><!-- SIDEBAR: same as Chats --><div style="display:flex;flex-direction:column;gap:24px;width:720px;margin:0 auto;padding:40px 0;min-height:0"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:28px;font-weight:600;line-height:1.3">Token Visualizer</h1><div style="display:flex;align-items:center;gap:4px;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;height:32px">Your text</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;height:32px">Generated story</button></div><div style="display:flex;align-items:center;gap:12px;"><input aria-label="Text to inspect" placeholder="The small book began to glow." style="height:48px;border:0;border-radius:12px;background:#121624;padding:0 16px;font:14px Geist,sans-serif;color:#F5F1E8;flex:1"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;height:48px">Tokenize</button></div><div style="display:flex;align-items:center;gap:12px;"><span style="font-family:'Baloo Da 2',sans-serif;font-size:48px">7</span><span style="color:#9AA0B4;">tokens</span><span style="color:#9AA0B4;margin-left:auto">Space markers on</span></div><div style="display:flex;align-items:center;gap:4px;flex-wrap:wrap"><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFDF9A">The</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFC9C3">·small</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#C3E0FF">·book</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#B5EFEA">·began</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFD3AE">·to</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#BDF2D3">·glow</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#DBD3FF">.</span></div><span style="color:#9AA0B4;">Token IDs</span><div style="display:flex;align-items:center;gap:12px;"><span style="font-family:'Geist Mono',monospace;font-size:15px">412 587 933 1204 301 2250 17</span><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;margin-left:auto">Copy IDs</button></div></div></div>
```

### Prediction Timeline

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><!-- SIDEBAR: same as Chats --><div style="display:flex;flex-direction:column;gap:24px;width:720px;margin:0 auto;padding:40px 0;min-height:0"><div style="display:flex;align-items:center;gap:12px;"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:28px;font-weight:600;line-height:1.3">Prediction Timeline</h1><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;margin-left:auto">The library after midnight ▾</button></div><div style="display:flex;align-items:center;gap:4px;flex-wrap:wrap"><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFDF9A">The</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFC9C3">·small</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#C3E0FF">·book</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#B5EFEA">·began</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#121624;color:#FFD3AE">·to</span><span style="font-family:'Geist Mono',monospace;font-size:15px;padding:6px 8px;border-radius:6px;background:#FFB627;color:#14213D">·glow</span></div><div style="display:flex;align-items:center;gap:4px;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#FFB627;color:#14213D;font:500 14px Geist,sans-serif;">▶ Play</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">Restart</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">Previous</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;">Next</button><div style="margin-left:auto"><div style="display:flex;align-items:center;gap:4px;"><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;height:32px">0.5×</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;height:32px">1×</button><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:transparent;color:#9AA0B4;font:500 14px Geist,sans-serif;height:32px">2×</button></div></div></div><div style="height:4px;border-radius:4px;background:linear-gradient(90deg,#FFB627 83%,#1C2233 83%)"></div><div style="display:flex;align-items:center;gap:12px;"><span style="color:#9AA0B4;">Step 6 of 7</span><span style="font-family:'Geist Mono',monospace;margin-left:auto">·glow · 42.00% · Rank #1</span></div><span style="color:#9AA0B4;">Next-token candidates</span><div style="display:flex;flex-direction:column;gap:6px;"><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#F5F1E8">·glow</span><div style="height:8px;border-radius:4px;width:546px;background:#FFB627"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">42%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·shine</span><div style="height:8px;border-radius:4px;width:234px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">18%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·move</span><div style="height:8px;border-radius:4px;width:143px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">11%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·hum</span><div style="height:8px;border-radius:4px;width:91px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">7%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·open</span><div style="height:8px;border-radius:4px;width:78px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">6%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·float</span><div style="height:8px;border-radius:4px;width:52px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">4%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·sing</span><div style="height:8px;border-radius:4px;width:39px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">3%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·fall</span><div style="height:8px;border-radius:4px;width:26px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">2%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·turn</span><div style="height:8px;border-radius:4px;width:26px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">2%</span></div><div style="display:flex;align-items:center;gap:16px;"><span style="font-family:'Geist Mono',monospace;width:56px;text-align:right;color:#9AA0B4">·fade</span><div style="height:8px;border-radius:4px;width:13px;background:#4A5270"></div><span style="color:#9AA0B4;font-family:'Geist Mono',monospace">1%</span></div></div></div></div>
```

### Model Explorer

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><!-- SIDEBAR: same as Chats --><div style="display:flex;flex-direction:column;gap:24px;width:720px;margin:0 auto;padding:40px 0;min-height:0"><div style="display:flex;align-items:center;gap:12px;"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:28px;font-weight:600;line-height:1.3">Model Explorer</h1><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;margin-left:auto">Refresh</button></div><div style="display:flex;align-items:center;gap:16px;padding:24px 0"><div style="display:flex;flex-direction:column;gap:0px;flex:1"><div style="font-family:'Baloo Da 2',sans-serif;font-size:44px;font-weight:600">24.4M</div><span style="color:#9AA0B4;">Parameters</span></div><div style="display:flex;flex-direction:column;gap:0px;flex:1"><div style="font-family:'Baloo Da 2',sans-serif;font-size:44px;font-weight:600">12</div><span style="color:#9AA0B4;">Layers</span></div><div style="display:flex;flex-direction:column;gap:0px;flex:1"><div style="font-family:'Baloo Da 2',sans-serif;font-size:44px;font-weight:600">6</div><span style="color:#9AA0B4;">Attention heads</span></div><div style="display:flex;flex-direction:column;gap:0px;flex:1"><div style="font-family:'Baloo Da 2',sans-serif;font-size:44px;font-weight:600">512</div><span style="color:#9AA0B4;">Context tokens</span></div></div><div style="display:flex;flex-direction:column;gap:0px;"><div style="display:flex;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid #1C2233"><span style="color:#9AA0B4;">Embedding size</span><div style="margin-left:auto">384</div></div><div style="display:flex;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid #1C2233"><span style="color:#9AA0B4;">Vocabulary</span><div style="margin-left:auto">8,192 (byte-level BPE)</div></div><div style="display:flex;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid #1C2233"><span style="color:#9AA0B4;">Dropout and FFN expansion</span><div style="margin-left:auto">0.1 and 4</div></div><div style="display:flex;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid #1C2233"><span style="color:#9AA0B4;">Dataset</span><div style="margin-left:auto">SimpleStories</div></div><div style="display:flex;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid #1C2233"><span style="color:#9AA0B4;">Best validation loss</span><div style="margin-left:auto">1.8493</div></div></div></div></div>
```

### Settings

```html
<div style="width:1280px;height:800px;display:flex;background:#0B0E17;color:#F5F1E8;font:14px/1.5 Geist,sans-serif;overflow:hidden"><!-- SIDEBAR: same as Chats --><div style="display:flex;flex-direction:column;gap:24px;width:720px;margin:0 auto;padding:40px 0;min-height:0"><div style="display:flex;align-items:center;gap:12px;"><h1 style="margin:0;font-family:'Baloo Da 2',sans-serif;font-size:28px;font-weight:600;line-height:1.3">Settings</h1><button style="height:40px;border:0;border-radius:99px;padding:0 16px;background:#121624;color:#F5F1E8;font:500 14px Geist,sans-serif;margin-left:auto">Reset defaults</button></div><div style="display:flex;flex-direction:column;gap:12px;"><div style="display:flex;align-items:center;gap:12px;">Temperature<span style="color:#9AA0B4;font-family:'Geist Mono',monospace;margin-left:auto">0.80</span></div><div style="height:4px;border-radius:4px;background:linear-gradient(90deg,#FFB627 40%,#1C2233 40%)"></div></div><div style="display:flex;flex-direction:column;gap:12px;"><div style="display:flex;align-items:center;gap:12px;">Top-K<span style="color:#9AA0B4;font-family:'Geist Mono',monospace;margin-left:auto">40</span></div><div style="height:4px;border-radius:4px;background:linear-gradient(90deg,#FFB627 20%,#1C2233 20%)"></div></div><div style="display:flex;flex-direction:column;gap:12px;"><div style="display:flex;align-items:center;gap:12px;">Max tokens<span style="color:#9AA0B4;font-family:'Geist Mono',monospace;margin-left:auto">128</span></div><div style="height:4px;border-radius:4px;background:linear-gradient(90deg,#FFB627 25%,#1C2233 25%)"></div></div><div style="display:flex;flex-direction:column;gap:0px;"><label style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #1C2233">Record probabilities<input type="checkbox" checked style="accent-color:#FFB627;width:18px;height:18px"></label><label style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #1C2233">Stop at story end<input type="checkbox" checked style="accent-color:#FFB627;width:18px;height:18px"></label><label style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #1C2233">Fixed seed<input type="checkbox"  style="accent-color:#FFB627;width:18px;height:18px"></label><label style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #1C2233">Show space markers (·)<input type="checkbox" checked style="accent-color:#FFB627;width:18px;height:18px"></label></div><div style="display:flex;flex-direction:column;gap:4px;">Appearance<span style="color:#9AA0B4;">Choose Light or Dark from the menu at the top right: ⋮, then Settings.</span></div></div></div>
```
