# Behind the Mask AI v0.2

An offline, explainable hybrid symbolic/retrieval system built from the supplied diagrams.net assignment source. It uses no LLM, paid service, database, tracking, or internet connection at runtime.

## Verified scope

- 68/68 concept nodes extracted from `source/AI-assignment.drawio`.
- 68/68 semantic edges extracted, with relation text taken from each edge's label cell.
- 65 edges have explicit XML endpoints.
- 3 disconnected XML endpoints are geometry-resolved and remain explicitly marked with coordinates, evidence, and confidence in `data/knowledge.json`.
- Original spellings are retained in `raw_label`; corrected query/display spellings are separate in `label`.
- Diagram, supplementary, and inferred knowledge are distinct layers.

The three geometry resolutions are:

| XML edge | Resolution | Evidence summary |
|---|---|---|
| `Qfi...-15` | Sheng → Male Characters | target point lies inside the target node bounds |
| `Qfi...-21` | Red → Loyalty | source point lies inside the Red node bounds |
| `Qfi...-22` | Red → Bravery | source point lies inside the Red node bounds |

These have high geometric confidence, but they are not misrepresented as explicit XML endpoints.

## Architecture

`data/knowledge.json` is the single shared knowledge artifact. The Python engine loads it directly; the browser obtains that exact object from `/api/knowledge`.

- `btm/engine.py`: normalisation, aliases, typo tolerance, entity detection, TF-IDF retrieval, context, graph querying, forward/backward chaining, confidence, abstention, provenance.
- `btm/server.py`: dependency-free local JSON API and static UI server.
- `btm/cli.py`: one-shot and conversational terminal interface.
- `web/`: offline browser UI and evidence inspector.
- `tools/extract_drawio.py`: reproducible XML-to-JSON extractor with assertions.
- `tests/`: per-node/per-edge coverage, adversarial, inference, context, provenance, API, and UI integration checks.

## Run locally

Python 3.10 or newer is required.

```bash
python -m unittest discover -s tests -v
python -m btm.cli "What does red symbolize?" --json
python -m btm.server --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765`. The UI is offline, but must be opened through the included local server because browsers normally block `file://` pages from fetching JSON.

API examples:

```bash
curl http://127.0.0.1:8765/api/health
curl -X POST http://127.0.0.1:8765/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Does Traditional Instruments include Dizi?"}'
```

## EDEN-safe installation

Extract the package into a **new directory owned by your normal EDEN user**, then run:

```bash
cd Behind-the-Mask-AI-v0.2
sh install.sh
.venv/bin/python -m btm.server --host 127.0.0.1 --port 8765
```

The installer is intentionally conservative: it writes only `.venv` inside this project. It does not invoke `sudo`, package managers, Docker, systemd, web-server configuration, `/srv`, or any pre-existing EDEN path. Binding to `0.0.0.0` or adding a reverse proxy is a separate deployment decision; inspect EDEN's existing configuration first. No EDEN changes are included in this package.

## GitHub auto-deploy on Eden

Eden checks `main` every minute. Each new commit is extracted to a separate release directory and tested before activation. The service keeps its LAN address at `192.168.0.16:8765`. If startup or the health check fails, the deploy script restores the previous release.

On Eden, generate a key for this repository and copy the printed public key into **Settings → Deploy keys → Add deploy key** on GitHub. Leave write access unchecked.

```bash
ssh-keygen -t ed25519 -N '' -f "$HOME/.ssh/behind-the-mask-deploy" -C eden-behind-the-mask
cat "$HOME/.ssh/behind-the-mask-deploy.pub"
```

Then install the user services on Eden. Keep the existing system service running until the clone and tests pass.

```bash
mkdir -p "$HOME/eden-src" "$HOME/.config/systemd/user"
git clone -c core.sshCommand='ssh -o BatchMode=yes -o IdentitiesOnly=yes -i ~/.ssh/behind-the-mask-deploy' \
  git@github.com:solis016100/Behind-the-Mask.git "$HOME/eden-src/Behind-the-Mask"
cd "$HOME/eden-src/Behind-the-Mask"
python3 -m unittest discover -s tests -q
install -m 644 deploy/*.service deploy/*.timer "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
sudo loginctl enable-linger "$USER"
```

Stop the old system service and start the first deployment. If the deployment fails, restart the old service with `sudo systemctl start "$old_service"`.

```bash
old_service=behind-the-mask-web.service
if ! systemctl is-active --quiet "$old_service"; then
  old_service=behind-the-mask-lan.service
fi
sudo systemctl stop "$old_service" &&
systemctl --user start behind-the-mask-deploy.service &&
systemctl --user enable behind-the-mask-web.service &&
systemctl --user enable --now behind-the-mask-deploy.timer &&
curl -fsS http://192.168.0.16:8765/api/health
```

After the new service passes the health check, disable the old permanent service if it was enabled with `sudo systemctl disable behind-the-mask-web.service`. Check deployment logs with `journalctl --user -u behind-the-mask-deploy.service -n 30`.

## Rebuild knowledge from the source

```bash
python tools/extract_drawio.py source/AI-assignment.drawio data/knowledge.json
python -m unittest discover -s tests -v
```

## Provenance policy

- `diagram`: direct source concepts and arrows. The three repaired endpoints say `geometry_resolved`.
- `supplementary`: independently verified facts with a `source_ref`; currently limited to UNESCO pages.
- `inferred`: generated at runtime by a named rule and retaining all supporting edge IDs.

Sources for supplementary facts:

- [UNESCO — Peking opera inscription decision](https://ich.unesco.org/en/decisions/5.COM/6.7), used for the context about what facial makeup communicates and how the dizi is used.
- [UNESCO — Peking opera](https://ich.unesco.org/en/RL/peking-opera-00418)
- [UNESCO — Yueju (Cantonese) opera](https://ich.unesco.org/en/RL/cantonese-opera-00203)
- [UNESCO — Kun Qu opera](https://ich.unesco.org/en/RL/kun-qu-opera-00004)

## Limitations

- This is a compact symbolic/retrieval engine, not a generative language model. Answers are intentionally bounded by stored facts.
- English queries are best supported. Diagram spelling corrections and a small alias set are included, not multilingual morphological analysis.
- Forward chaining currently implements containment transitivity only. This avoids culturally risky over-generalisation.
- Geometry resolution is strong but still documented uncertainty; the source diagram should ideally be repaired by reconnecting those arrows.
- Supplementary coverage is deliberately small and source-controlled. It does not replace or silently modify assignment facts.
- Conversation state is process-local and shared by the single demonstration server handler; production multi-user deployment should use per-session state.

## Test interpretation

Coverage tests iterate over all 68 node records and all 68 edge records. Passing them proves structural extraction and referential integrity, not universal cultural correctness. Adversarial tests verify abstention and refusal to invent a requested false statement. Integration tests start the real HTTP server on an ephemeral loopback port and exercise health, knowledge, ask, bad-input, and browser asset routes.

