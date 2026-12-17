extends Node
## One input of an AllOf gate. Point a switch or rope at this node.
signal opened(silent: bool)


func open(silent := false) -> void:
	opened.emit(silent)


func close() -> void:
	pass
