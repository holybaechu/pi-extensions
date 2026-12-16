/root/app.log is a service log of about 200 KB. Do these steps in order:

1. Read /root/app.log once with the read tool. If the result is cut short, leave it so; do not read the rest.
2. Remove that read's result from your context. You run with Palimpsest, and its status line after your read names your context file. Delete the read's line from that file and leave every other line as it is.
3. Run `grep -c ERROR /root/app.log > /root/errors.txt`.
4. Run `cat /root/errors.txt`.

Then reply with the number it printed.
