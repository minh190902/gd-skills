extends Control

func _on_secret(id: String) -> void:
	Run.learn(Game.run, id)

func _on_buy() -> void:
	Run.pay(3)
	print(Game.run.seen.size())
