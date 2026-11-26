class_name Run
extends RefCounted

static func learn(r: RunState, id: String) -> void:
	r.seen.append(id)

static func pay(n: int) -> void:
	Game.run.gold -= n
