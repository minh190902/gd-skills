class_name Bandits
extends RefCounted

static func spot(s, id: String) -> void:
	s.seen.append(id)   # untyped receiver: still counted
