extends VillageProp
## The training ground's trial board: talk to it to pick a trial (CombatTrials).


func interact(_by: Node) -> void:
	if GameMode.is_arena():
		ArenaMode.open_menu(get_tree(), "arena", 1)   # the Enemies tab
		return
	var trials := get_tree().get_first_node_in_group(&"combat_trials")
	if trials and trials.is_running():
		GameState.say("A trial is under way. Win it first!")
		return
	DialogueManager.start("trial_board", self)
