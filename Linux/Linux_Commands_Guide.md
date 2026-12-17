# Linux Commands Guide (Interview and Daily Use)

Focus: commands asked in interviews (SEI and similar companies), with special depth on `tar`, compression, permissions, processes, networking, text processing and troubleshooting. Every command has a short explanation and an example.

## 1. Linux Basics

- Linux is an open-source, multi-user, multitasking OS kernel. Distributions: Ubuntu, Debian (apt), RHEL, CentOS, Amazon Linux (yum/dnf).
- Everything is a file. The filesystem is one tree starting at `/` (root).
- The shell (bash) reads your commands. A command looks like: `command -options arguments`.

| Directory | Purpose |
|---|---|
| `/` | Root of the whole filesystem |
| `/home` | User home directories |
| `/root` | Home of the root user |
| `/etc` | System configuration files |
| `/var` | Variable data: logs (`/var/log`), spool, caches |
| `/tmp` | Temporary files (cleared on reboot) |
| `/usr` | User programs and libraries |
| `/bin`, `/sbin` | Essential binaries (sbin = admin tools) |
| `/opt` | Optional third-party software |
| `/dev` | Device files (disks, terminals) |
| `/proc` | Virtual files about processes and kernel |
| `/mnt`, `/media` | Mount points |
| `/boot` | Kernel and bootloader |

## 2. Navigation

| Command | Explanation |
|---|---|
| `pwd` | Print the current working directory |
| `ls` | List files |
| `ls -l` | Long format: permissions, owner, size, date |
| `ls -a` | Include hidden files (names starting with a dot) |
| `ls -lh` | Human-readable sizes (KB, MB) |
| `ls -lt` / `ls -ltr` | Sort by time, newest first / oldest first |
| `ls -R` | Recursive listing |
| `cd /var/log` | Change directory (absolute path) |
| `cd ..` | Go up one level |
| `cd ~` or `cd` | Go to home directory |
| `cd -` | Go back to the previous directory |
| `tree` | Show directory tree (may need install) |

## 3. Files and Directories

| Command | Explanation |
|---|---|
| `mkdir dir` | Create a directory |
| `mkdir -p a/b/c` | Create nested directories, no error if existing |
| `touch file.txt` | Create an empty file or update its timestamp |
| `cp a.txt b.txt` | Copy a file |
| `cp -r dir1 dir2` | Copy a directory recursively |
| `cp -p a b` | Copy preserving mode, owner, timestamps |
| `mv a.txt b.txt` | Rename or move a file |
| `rm file` | Delete a file (no recycle bin) |
| `rm -r dir` | Delete a directory and contents |
| `rm -rf dir` | Force delete, no prompt. Dangerous, double-check the path |
| `rmdir dir` | Delete an empty directory |
| `ln -s target link` | Create a symbolic (soft) link |
| `ln target link` | Create a hard link |
| `file a.bin` | Detect the file type |
| `stat a.txt` | Detailed file info (size, inode, times) |
| `basename /a/b/c.txt` | Print `c.txt` |
| `dirname /a/b/c.txt` | Print `/a/b` |

Soft link vs hard link: a soft link is a pointer to a path (breaks if target is deleted, works across filesystems). A hard link is another name for the same inode (survives deletion of the original name, same filesystem only).

## 4. Viewing File Content

| Command | Explanation |
|---|---|
| `cat file` | Print the whole file |
| `cat -n file` | Print with line numbers |
| `tac file` | Print in reverse line order |
| `less file` | Page through a file (q quit, / search, G end) |
| `more file` | Simple pager |
| `head -n 10 file` | First 10 lines |
| `tail -n 10 file` | Last 10 lines |
| `tail -f app.log` | Follow a log live (very common in interviews) |
| `tail -F app.log` | Follow even across log rotation |
| `wc -l file` | Count lines (`-w` words, `-c` bytes) |
| `sort file` | Sort lines (`-n` numeric, `-r` reverse, `-u` unique) |
| `uniq` | Remove adjacent duplicates (use after `sort`); `-c` counts |
| `cut -d',' -f1,3 file` | Extract fields 1 and 3 of a CSV |
| `diff a b` | Show differences between files |
| `echo "text"` | Print text |
| `nl file` | Number lines |

## 5. Searching

### grep (search inside files)

| Command | Explanation |
|---|---|
| `grep "error" app.log` | Lines containing "error" |
| `grep -i "error" f` | Case-insensitive |
| `grep -n "error" f` | Show line numbers |
| `grep -v "debug" f` | Invert match (lines without) |
| `grep -c "error" f` | Count matching lines |
| `grep -r "TODO" .` | Recursive search in a directory |
| `grep -l "TODO" *.java` | Only list file names |
| `grep -w "id" f` | Whole word match |
| `grep -E "err\|warn" f` | Extended regex (OR) |
| `grep -A2 -B2 "ERROR" f` | 2 lines after and before the match |

### find (search for files)

| Command | Explanation |
|---|---|
| `find . -name "*.log"` | By name |
| `find / -iname "readme*"` | Case-insensitive name |
| `find . -type f` / `-type d` | Files only / directories only |
| `find . -size +100M` | Larger than 100 MB |
| `find . -mtime -1` | Modified in the last 1 day |
| `find . -mtime +7` | Modified more than 7 days ago |
| `find . -user bob` | Owned by bob |
| `find . -perm 777` | With exact permissions |
| `find . -name "*.tmp" -delete` | Find and delete |
| `find . -name "*.log" -exec rm {} \;` | Run a command for each match |
| `find . -name "*.log" -mtime +30 -exec gzip {} \;` | Compress logs older than 30 days |

Other: `locate name` (fast, uses a database updated by `updatedb`), `which java` (path of the executable), `whereis ls`, `type cmd`.

## 6. Permissions and Ownership

`ls -l` output: `-rwxr-xr-- 1 bob dev 120 Jan 1 a.sh`

- 1st char: type (`-` file, `d` directory, `l` link).
- Next 9 characters: owner, group, others, each `rwx`.
- r=4, w=2, x=1. So `rwxr-xr--` = 754.

| Command | Explanation |
|---|---|
| `chmod 755 file` | Owner rwx, group r-x, others r-x |
| `chmod 644 file` | Owner rw-, others read only (typical for files) |
| `chmod 600 key.pem` | Only owner can read/write (needed for SSH keys) |
| `chmod +x script.sh` | Make executable |
| `chmod u+x,g-w,o-r file` | Symbolic mode (u user, g group, o others, a all) |
| `chmod -R 755 dir` | Recursive |
| `chown bob file` | Change owner |
| `chown bob:dev file` | Change owner and group |
| `chown -R bob:dev dir` | Recursive |
| `chgrp dev file` | Change group |
| `umask` | Show default permission mask (022 gives 644 files, 755 dirs) |

Special bits: SUID (`4`, run as owner), SGID (`2`, inherit group on directories), sticky bit (`1`, only owner may delete in the directory, e.g. `/tmp`). Example: `chmod 4755 file`, `chmod +t dir`.

## 7. Users and Groups

| Command | Explanation |
|---|---|
| `whoami` | Current user |
| `id` | UID, GID and groups |
| `who` / `w` | Who is logged in |
| `last` | Login history |
| `sudo cmd` | Run as root |
| `su - bob` | Switch to user bob with his environment |
| `useradd -m -s /bin/bash bob` | Create a user with a home directory |
| `passwd bob` | Set a password |
| `usermod -aG docker bob` | Add bob to the docker group (`-a` is important, append) |
| `userdel -r bob` | Delete user and home |
| `groupadd dev` | Create a group |
| `groups bob` | Groups of a user |

Files: `/etc/passwd` (users), `/etc/shadow` (password hashes), `/etc/group` (groups), `/etc/sudoers` (edit with `visudo`).

## 8. tar, Compression and Archiving (Very Important)

`tar` bundles many files into one archive (a "tarball"). By itself it does not compress; compression comes from `gzip` (`.tar.gz`/`.tgz`), `bzip2` (`.tar.bz2`) or `xz` (`.tar.xz`).

### tar options

| Option | Meaning |
|---|---|
| `-c` | Create an archive |
| `-x` | Extract an archive |
| `-t` | List contents without extracting |
| `-v` | Verbose (show files processed) |
| `-f` | File name of the archive (must be the last option before the name) |
| `-z` | Use gzip |
| `-j` | Use bzip2 |
| `-J` | Use xz |
| `-C dir` | Change to directory (extract destination) |
| `-r` | Append files to an existing (uncompressed) archive |
| `-u` | Update, add only newer files |
| `--exclude=pattern` | Skip matching files |
| `-p` | Preserve permissions |
| `--strip-components=N` | Drop N leading path parts while extracting |
| `-T list.txt` | Read file names from a list |

Memory trick: **c**reate = `czvf`, e**x**tract = `xzvf`, lis**t** = `tzvf`.

### tar examples

| Command | Explanation |
|---|---|
| `tar -cvf backup.tar mydir/` | Create an uncompressed archive |
| `tar -czvf backup.tar.gz mydir/` | Create a gzip-compressed archive |
| `tar -cjvf backup.tar.bz2 mydir/` | Create a bzip2-compressed archive |
| `tar -cJvf backup.tar.xz mydir/` | Create an xz-compressed archive (best ratio, slower) |
| `tar -czvf b.tar.gz file1 file2 dir1` | Archive multiple items |
| `tar -tvf backup.tar` | List contents of a tar |
| `tar -tzvf backup.tar.gz` | List contents of a tar.gz |
| `tar -xvf backup.tar` | Extract to current directory |
| `tar -xzvf backup.tar.gz` | Extract a tar.gz |
| `tar -xzvf backup.tar.gz -C /tmp/restore` | Extract into a specific directory (it must exist) |
| `tar -xzvf backup.tar.gz dir/file.txt` | Extract a single file |
| `tar -czvf b.tar.gz --exclude='*.log' mydir/` | Exclude files while creating |
| `tar -rvf backup.tar newfile` | Add a file to an existing archive |
| `tar -czvf b_$(date +%F).tar.gz mydir/` | Name with today's date, e.g. `b_2026-01-15.tar.gz` |
| `tar -xzvf a.tar.gz --strip-components=1` | Remove the top-level folder when extracting |
| `tar -czf - mydir/ \| ssh user@host "cat > b.tar.gz"` | Stream an archive over SSH |
| `tar -cpzvf b.tar.gz /etc` | Preserve permissions (common for system backups) |

### gzip, bzip2, xz, zip

| Command | Explanation |
|---|---|
| `gzip file` | Compress, replaces the file with `file.gz` |
| `gzip -k file` | Keep the original |
| `gzip -9 file` | Maximum compression |
| `gunzip file.gz` | Decompress (also `gzip -d`) |
| `zcat file.gz` | View a gz file without extracting |
| `bzip2 file` / `bunzip2 file.bz2` | bzip2 compress / decompress |
| `xz file` / `unxz file.xz` | xz compress / decompress |
| `zip -r out.zip dir/` | Create a zip of a directory |
| `zip -e out.zip file` | Password-protected zip |
| `unzip out.zip` | Extract a zip |
| `unzip out.zip -d /tmp/x` | Extract into a directory |
| `unzip -l out.zip` | List contents |
| `jar -cvf app.jar .` | Java archive (jar is zip format) |

Compare: gzip is fast with good ratio; bzip2 is slower with better ratio; xz is slowest with best ratio.

### Other archive and copy tools

| Command | Explanation |
|---|---|
| `cpio` | Older archive tool, used with `find` (`find . \| cpio -o > a.cpio`) |
| `dd if=/dev/sda of=disk.img bs=4M` | Low-level block copy (disk images) |
| `rsync -avz src/ dest/` | Efficient copy and sync (see section 13) |

## 9. Text Processing

### Redirection and pipes

| Syntax | Explanation |
|---|---|
| `cmd > file` | Write stdout to a file (overwrite) |
| `cmd >> file` | Append stdout |
| `cmd 2> err.txt` | Redirect stderr |
| `cmd > out.txt 2>&1` | Send both stdout and stderr to one file |
| `cmd < file` | Read stdin from a file |
| `cmd1 \| cmd2` | Pipe: output of cmd1 becomes input of cmd2 |
| `cmd \| tee file` | Show output and save it |
| `cmd > /dev/null 2>&1` | Discard all output |
| `cmd1 && cmd2` | Run cmd2 only if cmd1 succeeds |
| `cmd1 \|\| cmd2` | Run cmd2 only if cmd1 fails |
| `cmd1 ; cmd2` | Run sequentially regardless |
| `cmd &` | Run in the background |

Descriptors: 0 = stdin, 1 = stdout, 2 = stderr.

### sed (stream editor)

| Command | Explanation |
|---|---|
| `sed 's/old/new/' f` | Replace first match per line |
| `sed 's/old/new/g' f` | Replace all matches |
| `sed -i 's/old/new/g' f` | Edit the file in place |
| `sed -n '5,10p' f` | Print lines 5 to 10 |
| `sed '3d' f` | Delete line 3 |
| `sed '/^#/d' f` | Delete comment lines |

### awk (column processing)

| Command | Explanation |
|---|---|
| `awk '{print $1}' f` | Print first column |
| `awk -F',' '{print $2}' f` | Use comma as the separator |
| `awk '$3 > 100' f` | Lines where column 3 is above 100 |
| `awk '{sum+=$2} END {print sum}' f` | Sum column 2 |
| `awk 'NR==5' f` | Print line 5 |
| `awk '{print NF}' f` | Number of fields per line |

### Useful one-liners

| Command | Explanation |
|---|---|
| `sort f \| uniq -c \| sort -nr \| head` | Top repeated lines |
| `awk '{print $1}' access.log \| sort \| uniq -c \| sort -nr \| head` | Top client IPs in a web log |
| `grep -c ERROR app.log` | Count errors |
| `tr 'a-z' 'A-Z' < f` | Convert to uppercase |
| `xargs` | Build commands from input: `find . -name "*.tmp" \| xargs rm` |
| `paste a b` | Merge files side by side |
| `column -t f` | Align into columns |

## 10. Processes and Jobs

| Command | Explanation |
|---|---|
| `ps` | Processes of the current shell |
| `ps aux` | All processes (user, PID, CPU, memory) |
| `ps -ef` | Full format listing with PPID |
| `ps aux \| grep java` | Find a process |
| `pgrep java` | PIDs by name |
| `top` | Live process monitor (`P` sort CPU, `M` sort memory, `q` quit) |
| `htop` | Friendlier top (install needed) |
| `kill PID` | Send SIGTERM (graceful stop) |
| `kill -9 PID` | SIGKILL (force) |
| `kill -l` | List signals |
| `killall name` / `pkill name` | Kill by name |
| `nice -n 10 cmd` | Start with lower priority |
| `renice -n 5 -p PID` | Change priority of a running process |
| `jobs` | Background jobs of this shell |
| `bg` / `fg` | Resume a job in the background / foreground |
| `Ctrl+Z` / `Ctrl+C` | Suspend / interrupt a process |
| `nohup cmd &` | Keep running after logout; output to `nohup.out` |
| `lsof -i :8080` | Which process uses port 8080 |
| `lsof file` | Which process has a file open |
| `uptime` | Load average and uptime |
| `watch -n 2 cmd` | Re-run a command every 2 seconds |

Common signals: SIGHUP 1 (reload), SIGINT 2 (Ctrl+C), SIGKILL 9 (cannot be caught), SIGTERM 15 (default), SIGSTOP 19.

Zombie process: finished child whose parent has not collected its exit status (shows state `Z`). Fix by fixing/restarting the parent.

## 11. Memory, Disk and System Info

| Command | Explanation |
|---|---|
| `free -h` | Memory usage (human readable) |
| `vmstat 2 5` | Memory, CPU and IO stats every 2s, 5 times |
| `iostat` | Disk IO stats (sysstat package) |
| `df -h` | Disk space per filesystem |
| `df -i` | Inode usage |
| `du -sh dir` | Size of a directory |
| `du -sh * \| sort -h` | Which items are largest |
| `lsblk` | Block devices and partitions |
| `fdisk -l` | Partition tables |
| `mount` / `umount /mnt/x` | Show or mount / unmount filesystems |
| `mount /dev/sdb1 /mnt/data` | Mount a partition |
| `uname -a` | Kernel and system info |
| `hostname` | Machine name |
| `cat /etc/os-release` | Distribution info |
| `lscpu` | CPU details |
| `date` | Current date/time |
| `cal` | Calendar |
| `history` | Previous commands (`!123` re-runs number 123, `Ctrl+R` searches) |
| `reboot` / `shutdown -h now` | Restart / power off |
| `dmesg` | Kernel messages |
| `env` / `printenv` | Environment variables |
| `export VAR=value` | Set an environment variable |
| `alias ll='ls -l'` | Create a shortcut |

Tip: disk full but `df -h` shows space? Check `df -i` (inodes exhausted) or deleted files still held open by a process (`lsof \| grep deleted`).

## 12. Package Management

| Distribution | Commands |
|---|---|
| Debian/Ubuntu (apt) | `sudo apt update`, `sudo apt install nginx`, `sudo apt remove nginx`, `apt search x`, `dpkg -i pkg.deb`, `dpkg -l` |
| RHEL/CentOS/Amazon Linux (yum/dnf) | `sudo yum install httpd`, `sudo yum update`, `sudo yum remove httpd`, `rpm -qa`, `rpm -ivh pkg.rpm` |

## 13. Networking

| Command | Explanation |
|---|---|
| `ip addr` (`ifconfig`) | IP addresses of interfaces |
| `ip route` | Routing table |
| `ping -c 4 host` | Test reachability (4 packets) |
| `traceroute host` | Path to a host |
| `nslookup host` / `dig host` | DNS lookup |
| `curl -I url` | HTTP headers only |
| `curl -X POST -d '{"a":1}' -H "Content-Type: application/json" url` | POST request |
| `curl -o file url` | Save the response |
| `wget url` | Download a file |
| `ss -tulnp` | Listening ports and owning processes (`netstat -tulnp` older) |
| `netstat -an` | All connections |
| `telnet host 80` / `nc -zv host 80` | Test whether a port is open |
| `hostname -I` | Host IP addresses |
| `cat /etc/hosts` | Local name mappings |
| `cat /etc/resolv.conf` | DNS servers |
| `iptables -L` / `ufw status` | Firewall rules |
| `tcpdump -i eth0 port 80` | Capture packets |

### SSH, SCP and rsync

| Command | Explanation |
|---|---|
| `ssh user@host` | Remote login |
| `ssh -i key.pem ec2-user@host` | Login with a key file (key must be `chmod 400/600`) |
| `ssh-keygen -t ed25519` | Generate a key pair |
| `ssh-copy-id user@host` | Install your public key on the server |
| `scp file user@host:/path` | Copy to remote |
| `scp user@host:/path/file .` | Copy from remote |
| `scp -r dir user@host:/path` | Copy a directory |
| `rsync -avz src/ user@host:/dest/` | Sync (a archive, v verbose, z compress); only changed data is sent |
| `rsync -avz --delete src/ dest/` | Mirror, removing extras in dest |
| `ssh -L 8080:localhost:80 user@host` | Local port forwarding (tunnel) |

## 14. Services, Logs and Scheduling

### systemd

| Command | Explanation |
|---|---|
| `systemctl status nginx` | Service state |
| `systemctl start/stop/restart nginx` | Control a service |
| `systemctl reload nginx` | Reload config without stopping |
| `systemctl enable nginx` | Start at boot |
| `systemctl disable nginx` | Do not start at boot |
| `systemctl list-units --type=service` | List services |
| `systemctl daemon-reload` | Re-read unit files after editing |
| `journalctl -u nginx` | Logs of a service |
| `journalctl -u nginx -f` | Follow logs |
| `journalctl --since "1 hour ago"` | Logs for a period |

### Logs

Common files under `/var/log`: `syslog` or `messages` (system), `auth.log` or `secure` (logins), `dmesg`, `nginx/`, `httpd/`. Use `tail -f`, `grep`, and `logrotate` (config in `/etc/logrotate.d`) to rotate.

### cron

| Command | Explanation |
|---|---|
| `crontab -e` | Edit your schedule |
| `crontab -l` | List scheduled jobs |
| `crontab -r` | Remove all jobs |

Format: `minute hour day-of-month month day-of-week command`

- `*/5 * * * * /opt/check.sh` runs every 5 minutes.
- `0 2 * * * tar -czf /backup/b_$(date +\%F).tar.gz /data` runs a backup daily at 02:00 (escape `%` in cron).
- `0 0 * * 0 cmd` runs every Sunday at midnight.

Also: `at 10:00` (one-time job), `sleep 5`.

## 15. Editors

- `vi`/`vim`: `i` insert, `Esc` normal mode, `:w` save, `:q` quit, `:wq` save and quit, `:q!` quit without saving, `dd` delete line, `yy` copy line, `p` paste, `/text` search, `u` undo, `:set number` line numbers, `gg` top, `G` bottom.
- `nano file`: `Ctrl+O` save, `Ctrl+X` exit, `Ctrl+W` search.

## 16. Shell Scripting Basics

```bash
#!/bin/bash
# backup.sh - archive a directory and keep 7 days
SRC="/data"
DEST="/backup"
STAMP=$(date +%F)

if [ ! -d "$SRC" ]; then
  echo "Source missing" >&2
  exit 1
fi

tar -czf "$DEST/data_$STAMP.tar.gz" "$SRC" && echo "Backup done"
find "$DEST" -name "data_*.tar.gz" -mtime +7 -delete

for f in /var/log/*.log; do
  echo "Processing $f"
done
```

- Run: `chmod +x backup.sh` then `./backup.sh`.
- Variables: `NAME=bob` (no spaces), use `$NAME`. Arguments: `$1 $2`, count `$#`, all `$@`, exit status of last command `$?`, PID `$$`.
- Tests: `-f` file exists, `-d` directory, `-z` empty string, `-eq -ne -gt -lt` numbers, `==` strings.
- `while read line; do echo "$line"; done < file` reads a file line by line.
- `set -e` stops on first error; `set -x` debug trace.

## 17. Interview Scenarios

1. **Find the 5 largest files in a directory**: `find . -type f -exec du -h {} + | sort -rh | head -5`
2. **Which process uses port 8080 and kill it**: `lsof -i :8080` or `ss -tulnp | grep 8080`, then `kill -9 PID`.
3. **Count lines with ERROR in a log and show the last 20**: `grep -c ERROR app.log` and `grep ERROR app.log | tail -20`
4. **Backup a folder with today's date, exclude logs**: `tar -czvf backup_$(date +%F).tar.gz --exclude='*.log' /app`
5. **Extract a tar.gz to another folder**: `mkdir -p /tmp/out && tar -xzvf a.tar.gz -C /tmp/out`
6. **List contents of an archive without extracting**: `tar -tzvf a.tar.gz`
7. **Delete files older than 30 days**: `find /logs -type f -mtime +30 -delete`
8. **Server is slow, what do you check?** `uptime` (load), `top` (CPU/mem hogs), `free -h`, `df -h`, `iostat`, `ss -s`, `dmesg`, logs in `/var/log`.
9. **Disk is full**: `df -h`, then `du -sh /* 2>/dev/null \| sort -h`, find large files, check deleted-but-open files with `lsof`, check `df -i`.
10. **Replace a word in all files**: `grep -rl "old" . \| xargs sed -i 's/old/new/g'`
11. **Unique IPs in a log**: `awk '{print $1}' access.log \| sort -u \| wc -l`
12. **Run a job after logout**: `nohup ./job.sh > job.log 2>&1 &`
13. **Permission denied running a script**: `ls -l` then `chmod +x script.sh`.
14. **Cannot SSH with key (UNPROTECTED PRIVATE KEY)**: `chmod 400 key.pem`.
15. **Check if a service is up and enable at boot**: `systemctl status app`, `systemctl enable --now app`.

## 18. Frequently Asked Interview Questions

| Question | Short answer |
|---|---|
| What is the difference between `tar` and `gzip`? | tar bundles files into one archive; gzip compresses a single stream. `tar -z` combines both |
| `.tar.gz` vs `.zip`? | tar.gz keeps Unix permissions/owners and compresses the whole archive; zip compresses each file and is portable to Windows |
| What does `tar -czvf` mean? | Create, gzip, verbose, file name follows |
| How do you view tar content without extracting? | `tar -tvf` (or `-tzvf`) |
| Hard link vs soft link? | Hard link shares the inode; soft link points to a path |
| What is an inode? | Metadata structure for a file (owner, permissions, size, block pointers), not the name |
| `kill` vs `kill -9`? | SIGTERM allows cleanup; SIGKILL cannot be caught or ignored |
| What is `chmod 755`? | rwx for owner, r-x for group and others |
| `>` vs `>>`? | Overwrite vs append |
| What is a zombie process? | Finished process whose parent has not reaped it |
| `grep` vs `find`? | grep searches inside content; find searches the filesystem for files |
| `top` vs `ps`? | top is live and refreshing; ps is a snapshot |
| What is load average? | Average number of runnable/waiting processes over 1, 5, 15 minutes |
| `su` vs `sudo`? | su switches user (needs that user's password); sudo runs a command with privilege using your own credentials, and is audited |
| What is `/etc/passwd` vs `/etc/shadow`? | User account info vs hashed passwords (root only) |
| What are `stdin`, `stdout`, `stderr`? | File descriptors 0, 1, 2 |
| How to run a command in the background? | Append `&`; use `nohup` to survive logout |
| What does `2>&1` do? | Redirects stderr to wherever stdout goes |
| `rsync` vs `scp`? | rsync transfers only differences and can resume; scp copies everything |
| What is swap? | Disk space used as extra memory when RAM is full |
| What is a runlevel/target? | System state; systemd uses targets such as `multi-user.target` |
| `free` shows low free memory, is that bad? | Not necessarily; Linux uses spare RAM for cache. Look at "available" |
| How to check open ports? | `ss -tulnp` or `netstat -tulnp` |
| What is `sticky bit`? | On a directory, only file owner or root can delete files (e.g. `/tmp`) |
| What is `cron` vs `at`? | Recurring schedule vs one-time job |

## 19. One-Page Cheat Sheet

```
Navigate : pwd ls cd mkdir rm cp mv touch ln
View     : cat less head tail tail -f wc sort uniq cut
Search   : grep -rin  |  find . -name x -mtime +7
Perms    : chmod 755 | chown user:grp | umask
Archive  : tar -czvf a.tar.gz dir | tar -xzvf a.tar.gz -C dest | tar -tzvf a.tar.gz
Process  : ps aux | top | kill -9 PID | nohup cmd &
System   : df -h | du -sh | free -h | uptime | uname -a
Network  : ip addr | ss -tulnp | curl -I | ping | ssh | scp | rsync
Services : systemctl status|start|stop|enable | journalctl -u svc -f
Schedule : crontab -e  (m h dom mon dow cmd)
```

Practice tip: run each command in a safe Linux environment (WSL on Windows, an Ubuntu VM, or an EC2 instance) and create test files first. Never practice `rm -rf` or `chmod -R` on real directories.
