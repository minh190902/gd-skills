extends Node
## Autoload that holds the run in typed containers (fewer than 5 vars: found by the fallback).

var run: RunState
var day: int = 1

func new_run() -> void:
	run = RunState.new()
