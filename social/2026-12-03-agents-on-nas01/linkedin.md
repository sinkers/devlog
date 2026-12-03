All nine of my Claude Code sessions now run on one old server: a 16-thread Xeon with 78 GiB of RAM, one named tmux session per project.

- `ssh -t nas01 cc <project>` attaches to the project's session, or starts it and resumes the last conversation.
- A Mac mini does every iOS build. Agents reach it only through a forced ssh command with eight verbs, never a shell.
- One Hindsight memory bank is shared by every session, so a decision made in one project is recalled in another.

The same Raspberry Pi runs the 3D printer and shares its USB devices: serial boards over RFC2217 for the Macs, everything else over USB/IP.

Write-up in the first comment.
