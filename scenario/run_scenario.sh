#!/usr/bin/env bash
# Сценарий «генератор — критик» без участия человека.
#
#   bash scenario/run_scenario.sh                         # обычный запуск
#   tmux new -d -s hw3 'bash scenario/run_scenario.sh'    # запуск, который переживает обрыв связи
#   tmux attach -t hw3                                    # вернуться к сеансу
#
# Роли по очереди пишут на общую шину bus/: генератор — draft_N.md, критик — review_N.md.
# Сценарий останавливается, когда критик принял черновик или исчерпаны раунды.
# Состояние хранится в scenario/state: прерванный сценарий при повторном запуске продолжается.
#
# Защита от ложного успеха:
#   - файл роли удаляется перед её запуском, поэтому старый вердикт не засчитывается;
#   - ненулевой код модели, отсутствие файла и первая строка не с вердиктом — это провал,
#     а не «принято»; сценарий завершается с кодом 2 и пишет причину в журнал.
set -u
cd "$(dirname "$0")/.."

MODEL="${MODEL:-deepseek}"
MAX_ROUNDS="${MAX_ROUNDS:-3}"
BUS=bus
LOG=scenario/journal.log
STATE=scenario/state
mkdir -p "$BUS"

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$LOG"; }

# запись на шину регистрируется с контрольной суммой: по ней видно, кто и когда что написал
register() {
  local role="$1" file="$2"
  if [ -s "$file" ]; then
    local sum; sum="$(shasum -a 256 "$file" | cut -c1-16)"
    printf '%s | %s | %s | sha256 %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$role" "$file" "$sum" >> "$BUS/INDEX.md"
    return 0
  fi
  log "ошибка: роль «$role» не записала $file"
  return 1
}

# журнал и индекс ведёт только сценарий: всё, что роль дописала сама, отрезается
guard() {   # guard <файл> <сколько строк оставить>
  local file="$1" keep="$2" now
  now=$(wc -l < "$file" 2>/dev/null || echo 0)
  if [ "$now" -gt "$keep" ]; then
    head -n "$keep" "$file" > "$file.tmp" && mv "$file.tmp" "$file"
    log "предупреждение: роль дописала в $file — лишние строки отрезаны, журнал ведёт сценарий"
  fi
}

role() {   # role <имя> <раунд>; код возврата — код модели
  local name="$1" round="$2" prev=$(( $2 - 1 ))
  local prompt; prompt="$(sed -e "s/{round}/$round/g" -e "s/{prev}/$prev/g" "scenario/roles/$name.md")"
  local jlines ilines
  jlines=$(wc -l < "$LOG"); ilines=$(wc -l < "$BUS/INDEX.md")
  log "раунд $round: $name начал"
  ai4science run -m "$MODEL" "$prompt" > "scenario/run_${name}_${round}.log" 2>&1
  local code=$?
  guard "$LOG" "$(( jlines + 1 ))"        # +1 — строка «начал»
  guard "$BUS/INDEX.md" "$ilines"
  log "раунд $round: $name закончил, код $code"
  return $code
}

fail() {   # fail <причина> <состояние>
  log "итог: $1 — черновик не принят"
  echo "done $2" > "$STATE"
  exit 2
}

round=1; step=generator
if [ -f "$STATE" ]; then
  read -r round step < "$STATE"
  [ "$round" = done ] && { log "сценарий уже завершён: $step"; exit 0; }
  log "продолжение после остановки: раунд $round, шаг $step"
else
  log "начало сценария: модель $MODEL, раундов не больше $MAX_ROUNDS"
fi

while [ "$round" -le "$MAX_ROUNDS" ]; do
  if [ "$step" = generator ]; then
    rm -f "$BUS/draft_$round.md"                 # старый черновик не должен сойти за новый
    role generator "$round" || fail "ошибка модели на шаге generator, раунд $round" "ошибка модели в раунде $round"
    register генератор "$BUS/draft_$round.md" || fail "генератор не записал черновик в раунде $round" "нет черновика в раунде $round"
    step=critic; echo "$round $step" > "$STATE"
  fi

  rm -f "$BUS/review_$round.md"                  # старый вердикт не должен засчитаться
  role critic "$round" || fail "ошибка модели на шаге critic, раунд $round" "ошибка модели в раунде $round"
  register критик "$BUS/review_$round.md" || fail "критик не записал рецензию в раунде $round" "нет рецензии в раунде $round"

  verdict="$(head -1 "$BUS/review_$round.md")"
  case "$verdict" in
    "ВЕРДИКТ: принято")
      log "итог: черновик принят в раунде $round"
      echo "done принято в раунде $round" > "$STATE"
      exit 0 ;;
    "ВЕРДИКТ: отклонено")
      log "раунд $round: критик отклонил черновик" ;;
    *)
      fail "рецензия раунда $round не начинается с вердикта" "нет вердикта в раунде $round" ;;
  esac
  round=$(( round + 1 )); step=generator; echo "$round $step" > "$STATE"
done
log "итог: раунды исчерпаны, черновик не принят"
echo "done не принят за $MAX_ROUNDS раундов" > "$STATE"
exit 1
