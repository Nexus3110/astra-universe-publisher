# STOP AUTOASTRA

Owner-defined emergency command: when Abhay sends **STOP AUTOASTRA** as a command (rather than discussing it), immediately stop this project's automations and integrations.

## Stop procedure (do before disconnecting GitHub)
1. Set `.github/emergency-stop` to `true` on the default branch. Missing or invalid content also blocks publishing. The emergency switch overrides the PUBLISH_ENABLED variable and .github/publisher-enabled.
2. Disable scheduled / push publishing and any other project workflows or automations. Cancel queued and in-progress runs where authorized; the publishing job checks the stop switch again before publication. A request already accepted by Meta cannot necessarily be recalled.
3. Verify the stop in the remote repository. Revoke the AutoAstraa Instagram token and disconnect the app from its Instagram asset in Meta if necessary; never share the token. Disconnect the project GitHub connector access after disabling the automation; do not affect unrelated repositories without confirmation. Report any actions that require the owner to complete them.
4. Do not resume without Abhay's explicit authorization.

The command is a chat instruction, not a real-time keyword listener. For immediate independent control, disable the workflow in GitHub Actions and revoke the Meta token. Existing published posts are not deleted by an emergency stop.
