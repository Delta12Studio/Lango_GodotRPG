extends StaticBody2D
## The guardians' memorial at Guardian's Rest. Plain lore that points at the places
## the old guardian post left behind: the watchtower and the oath stone on the island.
const OATH := "\"We kept the road open so every child who left the village could find their way home. We watched from the tower. We swore our oath on the island stone.\" Below it, newer letters: \"For the next apprentice.\""


func interact(_by: Node) -> void:
	if not GameState.get_flag(&"read_memorial"):
		GameState.set_flag(&"read_memorial")
	GameState.say(OATH)
