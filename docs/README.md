---
level: 1
---

# Laser Challenge

Status of everything in this file: accepted, 2026-12-23, except the lines marked `proposed`. The documentation level (1, light) is accepted too.

## Context

**Problem.** The owner wants to play a laser shooting game through the house with a pistol that is already there. It has never been played: work stopped in February 2020 and again in August 2025, because there was no time to write the software and build the targets.

**Evidence.** The owner's own account on 2026-12-23, and this repository: firmware for one target and a server, with no recorded game. Nobody has said how often they would play. That is an assumption.

**Outcome.** One evening with a time trial: a single player walks through the house, shoots every target, the lights react to each hit, and the time is shown at the end.
Measure: 3 finished runs within 20 minutes, with at least 3 targets, without anyone touching software or a cable. Today: 0 runs.

**Constraints**

- Time is the only scarce thing. There is no budget limit and no deadline. A choice that saves building or upkeep beats one that adds features.
- There is one working pistol. Any other pistol is brought along, and is set up before it can be used.
- Home Assistant already runs on its own server in the home network (the owner, 2026-12-23). The game is added to it; this project does not install or host it.
- The repository is public: no passwords, keys or details of the house in it.
- Pistols send infrared light from an LED. A pistol with a real infrared laser is not used: the beam is invisible and can damage eyes.

**Out of scope for the first version**

- Player against player and co-op scores. All shots of one kind of pistol look the same, so a target cannot tell who fired. They also need something on the players that can be hit. They come back when a second pistol with its own code exists.
- Something on the TV. Lights are what makes the evening a success; see G-003.
- Building or changing pistols, a phone app, and online scores.

**Stakeholders.** The owner builds, plays and decides. People in the house: do the lights go back to normal after a game? Guests: can I use my own pistol without a long setup?

**Assumptions, most risky first**

| Assumption | How to test it |
| --- | --- |
| A target recognises the pistol across a room | T1, with one target, before more are built |
| One target takes at most an hour to build | T1: time the first one |
| Playing alone against the clock is fun more than once | The first evening |

## Domain

| Term | Meaning |
| --- | --- |
| Pistol | A toy that sends an infrared code when its trigger is pulled |
| Pistol code | The infrared code of one kind of pistol, as recorded by a target |
| Target | A device with an infrared receiver and a target light |
| Target light | The light on a target. On: still to be hit. Off: hit, or no run |
| Hit | A known pistol code received by a target whose target light is on |
| Run | One time trial, from the moment the target lights go on until all are off |
| Effect light | A normal light in the house that reacts to a hit |

## Decisions

All accepted on 2026-12-23.

- 0001: Targets run ESPHome instead of the firmware in `mcu/`. ESPHome covers wifi, updates over the air, recording and matching infrared codes, servos and Home Assistant by configuration. Rejected: extending the firmware (every one of those is code to write and maintain) and buying a laser tag set (does not use the pistol, and does not connect to the lights). Evidence: a trial firmware with a made-up pistol code, a light and a servo built for an ESP8266 with ESPHome 2026.12.2 (41% of memory, 32% of flash). It has not run on a board or seen the real pistol.
- 0002: Home Assistant runs the game, as one package file. Rejected for now: the server in `src/`, which would have to run, be reachable and be connected to the lights. It stays in the repository unused; it can return when scores need more than Home Assistant offers.
  `accepted`, 2026-12-23: the player's page is a second file next to the package, because Home Assistant reads a page from its own file. The package adds it to the sidebar.
- 0003: A target and the game share one thing: the target light. The game switches it on, a hit switches it off. There is no separate hit message, so a hit during a short wifi loss still arrives when the target is back. Cost: a target that restarts during a run comes back dark and counts as hit.
- 0004: Pistol codes live in one file that every target includes. Adding a pistol means recording its code, adding it there, and updating the targets over the air. Rejected for now: a learning mode on the target, which needs custom code and storage.
- 0005: Targets and effect lights are chosen with the Home Assistant labels `laser_target` and `laser_effect`, so moving or adding one needs no change to a file.

## Standards

- `accepted`, 2026-12-23: the game is tested on the oldest version it supports and on the current one: `make test HA_VERSION=2024.4.0` and `make test`.
- Everything runs in Docker through `make`: `make test T=<test>`, `make firmware` and `make secrets-check`. Nothing is installed on the host. Game tests run against a real Home Assistant container with simulated target lights.
- Wifi passwords and API keys live in `secrets.yaml`, which git ignores. `secrets.example.yaml` shows the keys.

## Specs

### Target

A device that shows whether it still has to be hit, and notices when it is. Out of scope: telling pistols apart, a finished housing.

- TARGET-001: The firmware builds for an ESP8266 from the files in the repository and `secrets.example.yaml`.
  Check: test `make firmware`
- TARGET-002: At 5 metres in a lit room, at least 18 of 20 aimed shots hit.
  Check: sign-off: the owner fires 20 shots and counts
- TARGET-003: On a hit the target light flashes and goes off, and Home Assistant shows it as off within 1 second.
  Check: sign-off: the owner watches 5 hits on the target and in Home Assistant
- TARGET-004: A shot at a target whose target light is off changes nothing.
  Check: sign-off: the owner fires 5 shots at a dark target
- TARGET-005: Another remote control does not hit: 20 presses of a TV remote at 1 metre leave the target light on.
  Check: sign-off: the owner presses 20 times
- TARGET-006: Following the README, a new pistol code is recorded, added to one file and working within 10 minutes.
  Check: sign-off: the owner does this with a button of a TV remote as the second pistol
- TARGET-007: After power-on the target is online in Home Assistant within 30 seconds, with its target light off.
  Check: sign-off: the owner unplugs and plugs in the target 3 times
- TARGET-008: One target is built from the parts list in at most 60 minutes, without a custom circuit board or a printed part.
  Check: sign-off: the owner times the second target
- TARGET-009: The repository holds no wifi password or API key.
  Check: scan `make secrets-check`

```gherkin
@TARGET-001
Scenario: The target firmware builds
  Given the repository with the example secrets
  When the firmware is built
  Then the build succeeds for an ESP8266
```

### Run

The time trial. The player starts it in Home Assistant, on a phone or dashboard. Out of scope: more than one player, scores other than time.

- RUN-001: 5 seconds after Start is pressed, the target light of every online target goes on and the time starts.
  Check: test `make test T=tests/test_run.py::test_start_lights_online_targets`
- RUN-002: When the last target light goes off, the run ends and shows its time in tenths of a second, at most 0.5 seconds off.
  Check: test `make test T=tests/test_run.py::test_last_hit_ends_run`
- RUN-003: A finished run that is faster than the best time replaces it. The best time survives a restart of Home Assistant.
  Check: test `make test T=tests/test_run.py::test_best_time`
- RUN-004: "New course" clears the best time, for when targets are added or moved.
  Check: test `make test T=tests/test_run.py::test_new_course`
- RUN-005: Cancel ends the run: all target lights go off, and no time is recorded.
  Check: test `make test T=tests/test_run.py::test_cancel`
- RUN-006: A run that is not finished after 10 minutes ends as with Cancel.
  Check: test `make test T=tests/test_run.py::test_time_limit`
- RUN-007: With no online target, Start does nothing except say so.
  Check: test `make test T=tests/test_run.py::test_no_targets`
- RUN-008: Start during the countdown or a run changes nothing.
  Check: test `make test T=tests/test_run.py::test_start_twice`
- RUN-009: A target that is offline at the start is not part of the run. One that goes offline during the run still counts as to be hit.
  Check: test `make test T=tests/test_run.py::test_offline_target`

`accepted`, 2026-12-23, found while building T2:

- A target that is offline when a run is cancelled or reaches the time limit cannot be switched off. If it comes back with its target light on, that light stays on until the next Start, a hit or Cancel.
- A target that was hit and then goes offline counts as to be hit again until it is back. If it is offline at the last hit, the run goes on until it returns, and that wait is in the time.
- When Home Assistant restarts during a run, the target lights stay as they are until the next Start, a hit or Cancel.
- When every target drops out during the countdown, no run starts and the message of RUN-007 is shown.
- The settings keep their value when Home Assistant restarts. Both are whole numbers from 1 to 60.
- Only lights with the label are targets; the label on anything else is ignored.

| Setting | Default | Set by |
| --- | --- | --- |
| Label `laser_target` | none | The owner, on each target light in Home Assistant |
| Countdown | 5 seconds | A number in Home Assistant |
| Time limit | 10 minutes | A number in Home Assistant |

```gherkin
@RUN-001
Scenario: Start lights the online targets
  Given 3 online targets
  When the player presses Start
  Then no target light is on during the countdown
  And after 5 seconds all 3 target lights are on

@RUN-002
Scenario: The last hit ends the run
  Given a run with 3 targets of which 2 are hit
  When the third target light goes off
  Then the run ends
  And the time shown is at most 0.5 seconds off

@RUN-003
Scenario: A faster run becomes the best time
  Given a best time of 60.0 seconds
  When a run ends in 45.2 seconds and Home Assistant restarts
  Then the best time is 45.2 seconds
  And a later run of 50.0 seconds does not change it

@RUN-004
Scenario: A new course clears the best time
  Given a best time of 45.2 seconds
  When the player presses New course
  Then there is no best time
  And the next finished run sets it

@RUN-005
Scenario: Cancel records nothing
  Given a run with 1 of 3 targets hit
  When the player presses Cancel
  Then all target lights are off
  And the best time and the last time are unchanged

@RUN-006
Scenario: The time limit ends a run
  Given a run that has reached the time limit with a target left
  Then all target lights go off
  And no time is recorded

@RUN-007
Scenario: Start without targets
  Given no online target
  When the player presses Start
  Then no run starts
  And a message says that no target is online

@RUN-008
Scenario: Start is pressed twice
  Given a run is going on
  When the player presses Start again
  Then the time goes on and the hit targets stay off

@RUN-009
Scenario: A target is offline
  Given 2 online targets and 1 offline target
  When a run starts, one target goes offline and the other is hit
  Then the run goes on until the first is back and hit
  And the target that was offline at the start is not needed
```

### Effect

Lights in the house react to hits. Out of scope: sound, the TV.

- EFFECT-001: During a run, each hit makes every effect light turn red within 1 second, for half a second. An effect light without colour goes to full brightness.
  Check: test `make test T=tests/test_effect.py::test_hit_flashes_lights`
- EFFECT-002: After the last flash, each effect light is back in the state it had before the run, also after Cancel.
  Check: test `make test T=tests/test_effect.py::test_lights_restored`
- EFFECT-003: Without effect lights, or with one offline, a run works the same.
  Check: test `make test T=tests/test_effect.py::test_no_effect_lights`
- EFFECT-004: Outside a run nothing flashes.
  Check: test `make test T=tests/test_effect.py::test_no_flash_outside_run`

`proposed`, 2026-12-23, found while building T3:

- The effect lights are chosen when a run starts. One that is offline then does not flash in that run.
- Every light in a Home Assistant group with the label flashes and is restored by itself. A group made elsewhere, such as in the Hue app or Zigbee2MQTT, counts as one light, so lights in it that differ may not all come back as they were. A light with both labels is only a target.
- Up to 30 effect lights are supported. With more, hits shortly after each other can leave lights red.
- Hits within half a second of each other give one longer flash.
- A target that was hit, goes offline and comes back flashes the lights again.
- Each effect light flashes and is put back by itself, so a slow one does not hold up the others. It is put back every half second, five times, because a light that reports its state late is skipped the first time. Such a light is red for longer than half a second. Whoever switches an effect light in that time sees it go back.
- A run that starts while lights still flash keeps the state that was last remembered for each light, normally from before the previous run.
- An effect light that goes offline while it is red, or that reports later than 2.5 seconds, can stay red. A later hit in the same run puts it back, or someone switches it. If it is still red when the next run starts, that is the state it goes back to. The same holds for every effect light when Home Assistant restarts during a flash.
- An effect light with only white tones turns cold white at full brightness. One that is already at full brightness shows little or nothing.
- Some lights remember their last colour. One that was off can come on red the next time someone switches it on.

| Setting | Default | Set by |
| --- | --- | --- |
| Label `laser_effect` | none | The owner, on each light in Home Assistant that must flash |

```gherkin
@EFFECT-001
Scenario: A hit flashes the lights
  Given a run and 2 effect lights, one of them without colour
  When a target is hit
  Then within 1 second the first is red and the other at full brightness

@EFFECT-002
Scenario: The lights go back to how they were
  Given an effect light at 40 percent warm white and one that is off
  When a run with 2 hits in the same second ends
  Then the first is at 40 percent warm white and the other is off

@EFFECT-003
Scenario: No effect lights
  Given no light has the label for effect lights
  When a run is played
  Then it ends with a time

@EFFECT-004
Scenario: A target light goes off outside a run
  Given no run
  When a target light is switched on and off
  Then no effect light changes
```

### Move

An extra: a target that swings on a servo. Out of scope: patterns, more than one servo per target.

- MOVE-001: The firmware builds with and without a servo; a target without one behaves as before.
  Check: test `make firmware`
- MOVE-002: While its target light is on, the target swings from side to side, at least 60 degrees in 2 seconds each way.
  Check: sign-off: the owner watches one run
- MOVE-003: Within 1 second after the target light goes off, by a hit or otherwise, the target stands still.
  Check: sign-off: the owner watches 5 hits and one Cancel
- MOVE-004: A swinging target still meets TARGET-002 at 3 metres.
  Check: sign-off: the owner fires 20 shots and counts

```gherkin
@MOVE-001
Scenario: Firmware with and without a servo
  Given one target with a servo and one without
  When the firmware is built
  Then both builds succeed
```

## Open questions

### G-001 Who plays
- Area:       context
- Target:     Context, stakeholders
- Question:   Who will play besides the owner, and how old are they?
- Evidence:   none; asked on 2026-12-23, not answered
- Default:    the owner alone; nothing in the first version depends on it
- Priority:   low
- Status:     open

### G-002 Parts at hand
- Area:       context
- Target:     the parts list of T1
- Question:   Which ESP boards, infrared receivers, servos and power supplies are already there?
- Evidence:   the old firmware is for an ESP8266 with a receiver and two LEDs; the owner named only the pistol
- Default:    a D1 mini board, a 38 kHz receiver and an LED per target, powered over USB
- Priority:   medium
- Status:     open

### G-003 Something on the TV
- Area:       specs
- Target:     Specs, Effect
- Question:   What should happen on which TV, and how is it connected to Home Assistant?
- Evidence:   part of the first idea, not of the successful evening
- Default:    not in the first version
- Priority:   low
- Status:     deferred
- Resolution: left out of the first version to save time, 2026-12-23

### G-004 The Home Assistant server
- Area:       context
- Target:     the installation steps of T2
- Question:   Which version runs, and will the targets be on a network it can reach?
- Evidence:   it answers on the home network and has a healthy, supported Supervisor (checked 2026-12-23), so add-ons can put files in its configuration folder; the version is not shown without a login
- Default:    version 2024.4 or later (needed for labels), and one network for both; a target that is not found by itself is added by its address
- Priority:   medium
- Status:     open
