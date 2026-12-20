# Aspect annotation guide

The taxonomy covers ten game aspects, together with `overall` and `none` for
review-level judgments. The [aspect lexicon](../configs/aspect_lexicon_v0.json)
contains the extractor's cue words; the categories are not limited to those cues.
A review may contain multiple aspects and sentiments.

## What to annotate

For each review, record zero or more **(aspect, sentiment, evidence)** triples:

- **Aspect:** what the reviewer talks about. Use one category from the table below.
- **Sentiment:** the reviewer's opinion about that aspect: `positive`, `negative`, `neutral` or `mixed`.
- **Evidence:** the shortest exact span copied from the review that shows both the aspect and the opinion. Copy it character for character, without paraphrasing or fixing typos. The evaluator rejects any span that is not an exact substring.

**Do not look at, or infer, `voted_up`.** The worksheet hides it on purpose. A reviewer who recommends a game can still criticize its servers, and a reviewer who does not recommend it can still praise its gameplay.

## Categories

| Aspect | Covers | Example cues | Does not cover |
| --- | --- | --- | --- |
| `gameplay` | Mechanics, controls, combat/gunplay, puzzles, heroes/classes/weapons, strategy, depth, difficulty, pacing, hero/weapon balance, replayability | "clever puzzles", "the gunplay", "lacks balance", "steep learning curve", "never gets old" | Team-balance problems in matches (`matchmaking_ranking`) |
| `modes_content` | Maps, levels, campaign, co-op/versus/casual modes as content, game length, workshop/mods/community maps | "co-op mode is awesome", "longer than the first", "workshop support", "missing content and maps" | Whether matches can be found in a mode (`matchmaking_ranking`) |
| `story_characters` | Story, plot, lore, characters, dialogue, writing, humor, voice acting, ending | "well written", "funny story and characters", "fenomenal voice acting" | Jokes the reviewer makes themselves |
| `audiovisual` | Graphics, visuals, art style, animation, music, sound, gore effects | "Graphics hold up", "nice music", "funny ragdolls" | FPS or stutter (`performance_stability`) |
| `performance_stability` | FPS, stutter, optimization, crashes, bugs, server/connection reliability, system requirements | "poorly optimized", "constant FPS fluctuations", "could run on a toaster", "Game isn't buggy" | Bot accounts or cheaters (`cheating_moderation`) |
| `matchmaking_ranking` | Matchmaking, queue times, ranked/MMR/Elo, team balance in matches, smurfs/boosters as a fairness issue | "matchmaking is complete and utter dogshit", "Rank system is broken", "smurf accounts in lower rank" | Penalties and reports (`cheating_moderation`) |
| `players_community` | Other players and the social experience: teammates, toxicity, community, playing with friends/randoms | "toxic teammates", "fun with friends", "lovely community" | Systems that punish players (`cheating_moderation`) |
| `cheating_moderation` | Cheaters/hackers, bot accounts, anti-cheat/VAC, bans, reports, behavior/communication scores, penalties, vote kicks | "anti-cheat is banning innocent players", "bots flood the servers", "worst commend and report system" | Developers' general neglect (`developer_support`) |
| `developer_support` | Developer/publisher care: updates, patches, fixes, neglect/abandonment, customer support | "abandoned by the developers", "no MAJOR updates", "Valve, fix your game" | A specific system being broken (label that system's aspect) |
| `value_monetization` | Price, value for money, free-to-play, skins/cosmetics, cases, gambling, paid subscriptions | "worth the 10 euro", "dirt cheap", "required to buy dota plus" | "Worth my time" with no money sense (`overall`) |

Special labels:

- `overall`: a judgment of the whole game with no specific aspect, such as "Great game", "10/10" or "masterpiece". Annotate it, but it is scored separately and kept out of O(u,i).
- `none`: write **one** row with `aspect=none` and empty sentiment and evidence when a review has no aspect and no overall judgment. Examples are pure jokes, off-topic text and non-English text. Without this row the review looks unannotated.

## Sentiment rules

1. `positive` / `negative`: the reviewer clearly praises or criticizes the aspect.
2. `neutral`: the aspect is mentioned with no opinion ("I mostly play co-op", "the game is free").
3. `mixed`: the same aspect gets both praise and criticism and you cannot separate them into two spans ("sea server still as bad a decade ago and I love it"). If they can be separated, use two rows with the same aspect. The evaluator merges positive and negative into `mixed` automatically.
4. **Sarcasm:** label what the reviewer means, not the literal words, and add `sarcasm` to notes. For example, "Very good game with no cheaters, all legit players, great VAC AI" is `cheating_moderation`, `negative`. Only call it sarcasm if the text gives clear evidence. If you aren't sure, add `uncertain` to notes.
5. **Past vs. present:** "The game used to be fun" describes the past. Label the opinion about the current state when the review gives one; otherwise label the past opinion and add `past_state` to notes.
6. **Comparisons:** "CS:GO was better by far" with no aspect named is `overall`, `negative` for the reviewed game. If an aspect is named ("clunky gameplay"), label that aspect.
7. **Requests or demands:** "Valve please fix the bot problem" implies the aspect is currently bad, so label it `negative` (`cheating_moderation`).

## Aspect rules for ambiguous cases

| Example | Decision | Reason |
| --- | --- | --- |
| "bots flood the servers, you cannot join a casual game" (TF2) | `cheating_moderation` negative; add `matchmaking_ranking` negative only if matchmaking itself is criticized | The cause named is bot accounts, not the server hardware |
| "Game is bugged ... Can't join games in EU West" | `performance_stability` negative | A technical failure to connect |
| "4 players can report you for communication abuse" | `cheating_moderation` negative | Criticizes the report/penalty system, not the people |
| "the people are terrible" | `players_community` negative | Criticizes other players |
| "smurfs and noob account buyers are 70% of the players" | `matchmaking_ranking` negative | Smurfing hurts match fairness. Use `cheating_moderation` only if hacks or cheats are mentioned |
| "fun to play with friends" | `players_community` positive | The social experience. Use `modes_content` only if a mode is named ("co-op mode is great") |
| "it runs great if u set graphics to low" | `performance_stability` positive | About performance, even though "graphics" appears |
| "Great game and the co-op mode is also awesome" | `overall` positive + `modes_content` positive | Two separate judgments |
| "The game is free, but the therapy after that isn't. 10/10" | `value_monetization` neutral + `overall` positive, `sarcasm`/`joke` in notes | Joke review; keep the literal price mention as neutral |
| "Peak gaming experience" after a list of abuse | `players_community` negative, `sarcasm` in notes | The context gives the meaning |
| "i mostly only collect the skins" | `value_monetization` neutral | Mention with no opinion |
| "Valve's TRUE Timeless Master Piece" | `overall` positive | No specific aspect; "Valve" alone is not `developer_support` |

## Genre coverage (v1)

Where topics from the wider catalogue go. The left column lists what reviewers write about; the right column is the aspect to use.

| Topic | Aspect |
| --- | --- |
| Difficulty, challenge, "git gud", boss fights, enemy and monster design as opponents | `gameplay` |
| Progression, levelling, loot, builds, skill trees, crafting and building systems, base building, resource gathering, survival needs (hunger, cold) | `gameplay` |
| Grind, repetitiveness, "gets boring after a while", run variety in roguelikes | `gameplay` |
| Controls, UI, menus, tutorial, learning curve, quality-of-life features, accessibility options | `gameplay` |
| Simulation realism and handling (trucks, cars, physics), management depth (cities, zoos, parks, colonies, empires), AI behaviour of allies or enemies | `gameplay` |
| VR feel and motion (Beat Saber), rhythm and timing | `gameplay` |
| Open world, world size, "so much to explore", exploration, side quests, missions, endgame, raids, dungeons, "nothing to do after the story", game length, replay content | `modes_content` |
| Expansions and DLC **as content** ("the DLC adds great biomes"), mods, workshop, sandbox and creative modes, single-player vs multiplayer availability, cross-play as a mode | `modes_content` |
| Story, quests as narrative, choices and consequences, companions, lore, worldbuilding, themes ("a representation of trauma and guilt"), writing, humour, voice acting, ending | `story_characters` |
| Graphics, art style, music, sound, and **atmosphere and tone**: immersion, horror and scariness, cosiness, beauty of the world | `audiovisual` |
| FPS, bugs, crashes, optimization, servers, netcode, **saves** (lost or corrupted saves, missing cloud saves), **platform compatibility** (Steam Deck, Linux, controller support, low-end laptops), launchers, login failures, required accounts, DRM that breaks the game or its mods | `performance_stability` |
| Updates, patches, early access progress, roadmaps, 1.0 release, communication, **publisher and company behaviour** ("greedy publisher", "♥♥♥♥ you Paradox"), removing features or content, customer support | `developer_support` |
| Price, sales, value for money, DLC **pricing** ("expansions cost $200+"), microtransactions, battle passes, subscriptions, pay-to-win (paid items that give an advantage), payment and purchase problems | `value_monetization` |
| Co-op with friends, other players, toxicity, griefing, voice chat, emergent social moments ("tricked my cousin into ringing the bell") | `players_community` |
| PvP matchmaking, ranked, lobbies, queue times, team balance in matches | `matchmaking_ranking` |
| Cheaters, hackers, anti-cheat, bans, reports and penalties | `cheating_moderation` |

### Catalogue-wide special cases

| Case | Decision |
| --- | --- |
| "It's a rip-off of Dark Souls", "better than Back 4 Blood", "not as good as the first game" with no aspect named | `overall` with the matching sentiment |
| Comparison that names an aspect ("felt shorter than the first", "the world felt small") | That aspect (`modes_content` here), sentiment for the reviewed game |
| Playtime boasts and addiction with no mechanism ("I'll do one run and 3 hours later I'm still going", "I can't stop playing") | `overall` positive. Add `joke` if it is framed as a complaint for comedic effect |
| "Fun", "cozy", "chaotic", "a blast" with no aspect | `overall`. "Cozy" or "scary" said about the mood or world is `audiovisual` |
| "Fun with friends", "play it with friends" | `players_community` positive |
| Paid DLC gear that trivializes content ("paid DLC equipment was EXTREMELY powerful") | `value_monetization` negative (pay-to-win); add `gameplay` negative only if balance itself is criticized apart from payment |
| "Can't log in because I can't pay with my bank card" | `value_monetization` negative (purchase problem) |
| "Added DRM and broke Steam Deck compatibility and mods" | `developer_support` negative for the decision; add `performance_stability` negative for the broken compatibility. Two rows |
| "Works on my bad laptop at low settings", "runs well on Steam Deck" | `performance_stability` positive |
| "My only complaint is they still haven't added cloud saving" | `performance_stability` negative, even if the review is positive overall |
| "Congrats on 1.0", "the devs keep adding free updates" | `developer_support` positive |
| Quoted in-game lines, copypasta, spoiler-free one-liners, role-play stories with no judgment | `none`, or `overall` if a judgment is stated |
| Personal circumstances ("my dog got hit by a car while I played") | Ignore; label only the judgment ("pretty fun" → `overall` positive) |
| "Despite a number of glaring flaws, one of the best games I have played" | `overall` positive only; unnamed flaws are not an aspect |
| Long essay-style reviews with headings | Label each aspect once per clear opinion; do not label headings ("Introduction", "Graphics:") on their own. Use the clause that carries the judgment as evidence |

Rule of thumb: when two categories seem to fit, choose the one that names **what the reviewer wants changed or praises**, not the side effect. If you are still unsure, add `ambiguous:<other_aspect>` to notes so the adjudication can revisit it.

## Evidence span rules

- Shortest span that contains both the aspect cue and the opinion, usually one clause.
- Copy it exactly, including typos ("fenomenal voice acting") and casing.
- Do not join text from different sentences. If the opinion and the aspect are in different sentences, take the sentence with the opinion and explain in notes.
- No surrounding quotes or trailing spaces.

## Notes vocabulary

Use comma-separated tags: `sarcasm`, `joke`, `uncertain`, `past_state`, `not_english`, `ambiguous:<aspect>`, `implicit` (aspect implied rather than named), and free text after the tags.

## Reference records and evaluation

Annotation records use `review_id`, `annotator_id`, `aspect`, `sentiment`,
`evidence` and `notes`. A review without an aspect or overall judgment uses a
`none` row. Evidence is copied from the review; validation checks allowed values
and exact spans. When a review has multiple labels, resolve differences before
using a single reference for extractor accuracy. The review vote is not an
aspect-sentiment label.

The sample assignments and recorded entries are in
[annotation_eval_v1/](annotation_eval_v1/). The scripts
`opinion_extract.py` and `opinion_evaluate.py` implement extraction and evaluation.
