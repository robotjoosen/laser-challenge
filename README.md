# Laser Challenge

A laser shooting game through the house. Targets light up, and you shoot them against the clock with an infrared pistol. Home Assistant runs the game.

What it does and why it is built this way: [docs/README.md](docs/README.md).

## Add the game to Home Assistant

You need Home Assistant 2024.4 or later, and a way to put files in its configuration folder, such as the File editor or Samba add-on.

1. Copy the folder `homeassistant/laser_challenge` from this repository into the configuration folder, next to `configuration.yaml`.
2. Add this to `configuration.yaml`. If there is a `homeassistant:` line already, add only the lines below it. If there is a `packages:` line with names below it, add only the last line:

   ```yaml
   homeassistant:
     packages:
       laser_challenge: !include laser_challenge/package.yaml
   ```

   If you already have a line such as `packages: !include_dir_named packages`, leave it, and move `package.yaml` to `packages/laser_challenge.yaml` instead. `dashboard.yaml` stays in `laser_challenge`. This does not work with `!include_dir_merge_named`.
3. In **Developer tools > YAML**, select **Check configuration**, and then restart Home Assistant.
4. In **Settings > Areas, labels & zones > Labels**, make the label `laser_target`.
5. Give that label to the light of each target: open the light, select the cog, and add the label. Put it on the light itself, not on its device.

**Laser Challenge** is now in the sidebar.

To let lights in the house flash red on each hit, make a second label, `laser_effect`, and give it to those lights, or to a Home Assistant group of them. For a group made in another app, such as Hue, label its lights one by one. Put it on the light itself, not on its device. To stop a light from flashing, remove the label. Changes count from the next run.

## Play

1. Open **Laser Challenge** on your phone and press **Start**.
2. After 5 seconds the targets light up and the time starts. Shoot every lit target.
3. The time stops at the last hit.

Lights with the label `laser_effect` flash red for half a second on each hit, and then go back to how they were before the run. A light without colour goes to full brightness instead.

**Cancel** stops the run without a time. **New course** clears the best time; use it when you add or move a target.

A run stops by itself after 10 minutes. Change this with `Laser time limit`, and the 5 seconds with `Laser countdown`, in **Settings > Devices & services > Entities**.

## Remove the game

1. Remove the lines from `configuration.yaml` and delete the folder `laser_challenge`. Delete `packages/laser_challenge.yaml` if you made it.
2. Restart Home Assistant.
3. In **Settings > Devices & services > Entities**, search for `laser` and delete what is left.
4. Delete the labels `laser_target` and `laser_effect`.

## Test

The tests need Docker and `make`. They play against a real Home Assistant with simulated targets.

```sh
make test
make test T=tests/test_run.py::test_cancel
make test HA_VERSION=2024.4.0
```
