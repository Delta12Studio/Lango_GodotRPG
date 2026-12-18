# Game data (UI & systems)

Plain JSON, edited by hand. `GameState` loads `items.json` and `quests.json` at start;
`DialogueManager` loads `dialogue/<id>.json` on demand. All of it is included in exports
(see the `include_filter` of the Web preset).

## items.json
`id -> { name, description, kind, icon, equippable, stackable, max_count, price, shop_count, ammo }`
- `equippable`: can sit in the HUD item slot (cycle with Tab / RB).
- `stackable` + `max_count`: counted in `GameState.item_counts` (bombs, arrows, potions).
- `ammo`: the HUD shows the count of that item (the bow shows arrows).
- `price` / `shop_count`: used by shops (`price` Glimmers buys `shop_count` of it).

Code: `GameState.give_item(&"bomb", 5)`, `has_item`, `item_count`, `consume_item`, `equip_item`.

## quests.json
`id -> { title, giver, stages: [{text}], rewards: {glimmers, items: [ids]} }`
Code: `start_quest`, `advance_quest` (past the last stage it completes and pays the rewards),
`complete_quest`, `quest_stage` (-1 = not started), `is_quest_active`, `is_quest_completed`.
The pause menu's Quests page lists them with the current stage text.

## shops.json (shop screen: `scenes/ui/shop.tscn`)
`id -> { name, keeper, greeting, stock: [{item, price?, requires?, once?}] }`
`requires` is a dialogue condition (e.g. `"item:bow"`). Items of kind `refill` (Recovery Hearts) heal
`heal` half hearts on the spot instead of going into the bag. A dialogue opens a shop with the
action `{"open_shop": "forest_shop"}`, which emits `DialogueManager.shop_requested`.

## world_map.json (world map: `scenes/ui/world_map.tscn`)
`{ regions: [{ name, art?, areas: [{ scene, id?, name?, pos? | east_of? | west_of? | north_of? | south_of? | inside?, screens? }] }] }`
- Each region is one map page. `id` defaults to the scene's file name (`overworld`, `village`, ...).
- Screens are read from the scene, never listed here: every 480x272 room with a walkable tile counts.
- Place an area with `pos: [x, y]` (in screens) or next to an earlier one, e.g. `"east_of": "village"`;
  the road (Warp `target_area` + `target_spawn`) between them lines the screens up.
- `inside: "<id>"` puts a small entrance mark (home, cave, dungeon door) on that area's screen; the
  screen comes from the parent's Warp or door `interior`, or give `screen: [x, y]`.
- `screens: {"x,y": "Oasis"}` optionally names screens (shown as "You are here").
- `art: {image, dim}` optionally draws the page as an illustrated map (PixelLab art, 1 image pixel =
  1 screen pixel) instead of flat blocks: the image covers the page's screen grid exactly, so each
  screen is `image size / grid size` (overworld: 396x144 for 9x2 screens = 44x72). Visited screens show
  `image`, the rest `dim` (`tools/make_world_map_art.py`). A page that grows screens needs new art.
- **Add a screen**: extend the level; the map picks it up. **Add an area**: add one line with its scene
  and `east_of`/`inside`. A dungeon also gets its own region so its rooms have a page.

## dialogue/<id>.json
```json
{
  "start": [{"if": "quest_done:lost_satchel", "node": "thanks"}, {"node": "hello"}],
  "nodes": {
    "hello": {
      "speaker": "Mira",
      "portrait": "res://assets/portraits/mira.png",
      "lines": ["Hi {player}!", "You have {glimmers} Glimmers. [color=#4ef0d0]Nice![/color]"],
      "actions": [{"set_flag": "met_mira"}],
      "choices": [{"text": "Bye", "next": "bye", "if": "glimmers>=10", "actions": []}],
      "next": "bye"
    }
  }
}
```
- `start`: a node id, or a list of `{if, node}` tried in order (first match wins).
- `lines`: one page each; BBCode allowed. `{player}`, `{glimmers}`, `{flag:name}` are filled in.
- `choices` show with the last line. A choice without `next` ends the dialogue.
- `"cancel": true` marks the choice that B / Esc moves the cursor to ("Back", "Leave", "Not now"); a second B picks it. Mark one per list; a list of topics only (no way out) leaves it unmarked and B does nothing.
- `next`: node after the last line when there are no choices; leave it out to end.

**Conditions** (`if`, combine with ` and `, negate with `!`): `flag:x`, `item:bow`,
`glimmers>=10`, `keys>=1`, `count:bomb>=1`, `quest:id=1` (stage), `quest_active:id`, `quest_done:id`.

**Actions**: `set_flag` (+ optional `value`), `clear_flag`, `give_glimmers`, `take_glimmers`,
`give_item` (id or `{id, count}`), `give_key`, `heal`, `start_quest`, `advance_quest`,
`complete_quest`, `save_game`, `open_shop`, `set_max_glimmers` (wallet upgrade), `add_heart_container`,
`take_item` (hand over a quest item), `event` (emits `DialogueManager.dialogue_event(name, args)`).
Any action can carry its own `if`.

Put an NPC in a level with `scripts/systems/dialogue_npc.gd` (set `dialogue_id`), or call
`DialogueManager.start("mira")` / `DialogueManager.say(["One line"], "Name")` from code.
`GameState.say(text)` (signs, chests) also shows in the dialogue box.
