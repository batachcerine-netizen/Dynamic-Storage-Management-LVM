#!/bin/bash

# Stop on errors, undefined variables, or failed commands in a pipeline.
set -euo pipefail

# LVM configuration.
VG="vg_ems"
LV="lv_storage"
LV_PATH="/dev/$VG/$LV"
MOUNT="/mnt/ems_storage"

# Monitoring configuration.
THRESHOLD=90
INTERVAL=5
EXTENSION=1024
MIN_FREE=16

# CSV log location.
LOG="$(dirname "$0")/../data/logs/p2.csv"

# Check root privileges.
if [[ $EUID -ne 0 ]]; then
    echo "Run with sudo."
    exit 1
fi

# Required commands.
for cmd in df vgs pvs lvextend pvcreate vgextend \
           awk findmnt mountpoint lsblk wipefs realpath date sleep; do
    command -v "$cmd" >/dev/null || {
        echo "Missing command: $cmd"
        exit 1
    }
done

# Verify that the storage is mounted.
if ! mountpoint -q "$MOUNT"; then
    echo "Error: $MOUNT is not mounted."
    exit 1
fi

# Verify that the logical volume exists.
if [[ ! -e "$LV_PATH" ]]; then
    echo "Error: Logical volume not found."
    exit 1
fi

# Prepare the CSV log.
mkdir -p "$(dirname "$LOG")"

if [[ ! -s "$LOG" ]]; then
    echo "Timestamp,Total_MB,Used_MB,Free_MB,Usage_Percent,Growth_MB_s,ETA_Seconds" > "$LOG"
fi

# Return the available free space in the volume group, in MB.
get_vg_free() {
    vgs --noheadings --units m --nosuffix -o vg_free "$VG" |
        awk '{printf "%.0f", $1}'
}

# Search for a genuinely unused physical disk.
# Never select the OS disk, a disk already used by LVM,
# a disk with partitions, or a disk containing filesystem signatures.
find_unused_disk() {

    local ROOT_SOURCE ROOT_DISK DISK TYPE PV FOUND

    ROOT_SOURCE=$(findmnt -nro SOURCE /)

    ROOT_DISK=""
    if [[ -b "$ROOT_SOURCE" ]]; then
        ROOT_DISK=$(realpath "$ROOT_SOURCE")
    fi

    # Examine every existing physical volume.
    while read -r PV; do
        [[ -n "$PV" ]] && PV=$(realpath "$PV")
        EXISTING_PVS+="${PV:-}"$'\n'
    done < <(pvs --noheadings -o pv_name 2>/dev/null)

    while read -r DISK TYPE; do

        [[ "$TYPE" != "disk" ]] && continue

        DISK=$(realpath "$DISK")

        # Never use the disk containing the operating system.
        if [[ -n "$ROOT_DISK" && "$DISK" == "$ROOT_DISK" ]]; then
            continue
        fi

        # Skip disks already registered as physical volumes.
        if grep -Fxq "$DISK" <<< "$EXISTING_PVS"; then
            continue
        fi

        # Only accept a disk without partitions or child devices.
        FOUND=$(lsblk -nrpo NAME "$DISK" | wc -l)
        if (( FOUND != 1 )); then
            continue
        fi

        # Skip disks with an existing filesystem or mount point.
        if lsblk -nrpo FSTYPE,MOUNTPOINTS "$DISK" |
            awk 'NF {found=1} END {exit !found}'; then
            continue
        fi

        # Skip disks with existing signatures.
        if wipefs -n "$DISK" 2>/dev/null |
            tail -n +2 | grep -q '[^[:space:]]'; then
            continue
        fi

        echo "$DISK"
        return 0

    done < <(lsblk -dnpo NAME,TYPE)

    return 1
}

# Extend the volume group if its free space is insufficient.
extend_vg_if_needed() {

    local FREE_VG NEW_DISK

    FREE_VG=$(get_vg_free)

    if (( FREE_VG >= MIN_FREE )); then
        return 0
    fi

    echo "Not enough free space in VG: ${FREE_VG} MB."
    echo "Searching for an unused physical disk..."

    EXISTING_PVS=""

    if ! NEW_DISK=$(find_unused_disk); then
        echo "ERROR: No safe unused physical disk found."
        return 1
    fi

    echo "New disk detected: $NEW_DISK"

    # Initialize the unused disk as an LVM physical volume.
    if ! pvcreate "$NEW_DISK"; then
        echo "ERROR: pvcreate failed."
        return 1
    fi

    # Add the new physical volume to the existing volume group.
    if ! vgextend "$VG" "$NEW_DISK"; then
        echo "ERROR: vgextend failed."
        return 1
    fi

    echo "Volume group successfully extended."

    FREE_VG=$(get_vg_free)
    echo "New VG free space: ${FREE_VG} MB"

    (( FREE_VG >= MIN_FREE ))
}

echo "P2 monitoring started..."
echo "Mount point: $MOUNT"
echo "Threshold: ${THRESHOLD}%"
echo "Extension size: ${EXTENSION} MB"
echo "--------------------------------"

# Previous measurements for growth calculations.
PREVIOUS_USED=0
PREVIOUS_TIME=0

# Main monitoring loop.
while true; do

    # Read storage information.
    read -r TOTAL USED FREE PERCENT < <(
        df -BM --output=size,used,avail,pcent "$MOUNT" |
        awk 'NR==2 {
            gsub(/M/,"",$1);
            gsub(/M/,"",$2);
            gsub(/M/,"",$3);
            gsub(/%/,"",$4);
            print $1,$2,$3,$4
        }'
    )

    NOW=$(date +%s)
    GROWTH=0
    ETA="N/A"

    # Calculate growth rate and estimated time to saturation.
    if (( PREVIOUS_TIME > 0 )); then

        ELAPSED=$((NOW - PREVIOUS_TIME))

        if (( ELAPSED > 0 )); then

            read -r GROWTH ETA < <(
                awk -v u="$USED" -v p="$PREVIOUS_USED" \
                    -v t="$ELAPSED" -v f="$FREE" \
                    'BEGIN {
                        r=(u-p)/t;
                        eta=(r>0)?int(f/r):-1;
                        printf "%.2f %d\n",r,eta
                    }'
            )

            [[ "$ETA" -lt 0 ]] && ETA="N/A"
        fi
    fi

    # Display current measurements.
    echo "[$(date '+%H:%M:%S')] Usage: ${PERCENT}% | Used: ${USED} MB | Free: ${FREE} MB"
    echo "Growth: ${GROWTH} MB/s | Time to saturation: ${ETA} seconds"

    # Save measurements for the dashboard.
    echo "$(date '+%Y-%m-%d %H:%M:%S'),$TOTAL,$USED,$FREE,$PERCENT,$GROWTH,$ETA" >> "$LOG"

    # Check whether the extension threshold has been reached.
    if (( PERCENT >= THRESHOLD )); then

        echo "WARNING: Storage threshold reached!"

        # Check VG capacity and add a new physical disk if necessary.
        if ! extend_vg_if_needed; then
            echo "ERROR: Unable to obtain additional VG space."
            break
        fi

        # Use 1024 MB or the remaining VG space, whichever is smaller.
        FREE_VG=$(get_vg_free)
        SIZE=$EXTENSION

        (( FREE_VG < SIZE )) && SIZE=$FREE_VG

        if (( SIZE < MIN_FREE )); then
            echo "ERROR: Insufficient space for LV extension."
            break
        fi

        echo "Extending logical volume by ${SIZE} MB..."

        # Extend the LV and resize its filesystem.
        if lvextend -L +"${SIZE}M" -r "$LV_PATH"; then
            echo "Logical volume successfully extended."
        else
            echo "ERROR: LV extension failed."
            break
        fi
    fi

    # Save current measurements for the next iteration.
    PREVIOUS_USED=$USED
    PREVIOUS_TIME=$NOW

    sleep "$INTERVAL"

done
