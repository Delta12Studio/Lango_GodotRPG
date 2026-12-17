extends StaticBody2D
## An optional inscription. The shield chest beside it remains freely accessible.
const OATH := "We kept the road open so every child who left the village could find their way home."


func interact(by: Node) -> void:
	if GameState.is_secret_found(&"guardian_echo"):
		GameState.say(OATH)
	elif by is Kiana and by.magic.release_ward():
		GameState.find_secret(&"guardian_echo")
		Audio.sfx(&"secret")
		GameState.say("The golden light fills the worn letters. " + OATH)
	else:
		GameState.say("A faded inscription. Only a figure inside a circle of golden light is still clear.")
