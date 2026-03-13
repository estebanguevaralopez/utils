# utils
collection of utilities to make life easier

## auto_stod.py
`auto_stod.py` manages STOD disk lifecycle for a given path.

- If the area is `Active` and within 10 days of expiration, it extends the area to bring remaining time close to 60 days.
- If the area is `Expired`, it reactivates the area for 60 days.
- It logs current status and actions taken.

Example usage (assuming you have these scripts under ~/bin ):

You can run manually
```bash
auto_stod.py /nfs/site/disks/mydisk
```

Recommended: set up a weekly cron (in this example, Sunday at 7am):
```cron
0 7 * * 0 auto_stod.py /nfs/site/disks/mydisk
```
if you want to log the output, use `tcsh -c`:
```cron
0 7 * * 0 /usr/intel/bin/tcsh -c 'auto_stod.py /nfs/site/disks/mydisk' >> /nfs/site/disks/mydisk/logs/auto_stod.log 2>&1
```

