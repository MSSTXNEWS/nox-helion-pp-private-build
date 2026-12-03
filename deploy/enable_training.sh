#!/bin/bash
# Включить обучение/ночное поглощение (создаёт гейт). Запускать ТОЛЬКО по слову владельца.
touch /workspace/nox/state/TRAIN_OK && echo "обучение РАЗРЕШЕНО (state/TRAIN_OK создан). Ночное поглощение активно."
# починить и поднять серверный тренер
supervisorctl start nox_self_build 2>&1 | tail -1
