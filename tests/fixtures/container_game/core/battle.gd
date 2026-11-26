class_name Battle
extends RefCounted

static func reveal(b: BattleState, id: String) -> void:
	b.seen.append(id)

static func fresh() -> BattleState:
	var bs := BattleState.new()
	bs.seen.clear()
	return bs
