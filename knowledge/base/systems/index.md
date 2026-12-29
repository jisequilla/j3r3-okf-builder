> Services, modules and deployable components.

# Systems

* [Platform package exporters](exporters.md) - build/export_copilot.py and build/export_m365.py generate the platform packages of the skills for other repos and for Microsoft 365 Copilot.
* [Knowledge Viewer](knowledge-viewer.md) - A page private to its owner, built by okf_viewer.py from a bundle and published as a Claude artifact, on which the owner reads the concepts, follows their links, sees them as a graph, and confirms or does not confirm each one at the version shown; okf_viewer.py --answers checks the stored answers against the bundle, and only the agent writes verified.
* [okf-builder plugin](plugin-okf-builder.md) - Package of 13 Agent Skills (okf-standard, init, capture, fragment, distill, review, lint, index, ask, migrate, projection, live, tickets) and the knowledge-architect agent, which apply profile knowledge/3.0.
* [OKF scripts](scripts-okf.md) - okf_init, okf_lint, okf_profile, okf_index, okf_migrate, okf_audit, okf_close, okf_projection, okf_obsidian and okf_viewer (Python ≥ 3.9 and PyYAML, run with uv) in okf-standard/scripts.
