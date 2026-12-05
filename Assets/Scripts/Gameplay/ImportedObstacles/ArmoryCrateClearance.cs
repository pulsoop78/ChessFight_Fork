using ChessFight.Gameplay;
using UnityEngine;

namespace ChessFight.ProtectKing
{
    // StateDrivenMover: the offline trial moves each load from the aisle to a free bay.
    public sealed class ArmoryCrateClearance : Obstacle
    {
        [SerializeField] ArmoryCourseContext context;
        [SerializeField] BoxCollider[] crates;
        [SerializeField] Transform[] bays;
        [SerializeField] GameObject shutter;
        [SerializeField, Min(.5f)] float pickupReach = 3;
        [SerializeField, Min(.5f)] float unloadReach = 2;
        [SerializeField, Range(.2f, .9f)] float carrySpeedScale = .55f;
        Vector3[] homes;
        Quaternion[] homeRotations;
        Transform[] carriers;
        bool[] stored, occupied;
        int runVersion;

        public int StoredCount { get; private set; }
        public int TotalCount => crates?.Length ?? 0;
        public bool IsOpen => StoredCount > 0 && StoredCount == TotalCount;
        public float CarrySpeedScale => Mathf.Clamp(carrySpeedScale, .2f, .9f);
        bool Running => isActiveAndEnabled && carriers != null && !ObstacleClock.Shared && (context == null || context.Running);

        void Awake()
        {
            if (TotalCount == 0 || bays == null || bays.Length != TotalCount || shutter == null)
            {
                Debug.LogError("Assign the armory crates, one storage bay per crate, and exit shutter.", this);
                enabled = false;
                return;
            }
            for (int i = 0; i < TotalCount; i++)
            {
                if (crates[i] != null && bays[i] != null) continue;
                Debug.LogError("Armory crate and bay references must be assigned.", this);
                enabled = false;
                return;
            }
            homes = new Vector3[TotalCount];
            homeRotations = new Quaternion[TotalCount];
            carriers = new Transform[TotalCount];
            stored = new bool[TotalCount];
            occupied = new bool[TotalCount];
            for (int i = 0; i < TotalCount; i++)
            {
                homes[i] = crates[i].transform.localPosition;
                homeRotations[i] = crates[i].transform.localRotation;
            }
            ResetCrates();
        }

        int CarriedIndex(Transform holder)
        {
            if (holder != null && carriers != null)
                for (int i = 0; i < carriers.Length; i++)
                    if (carriers[i] == holder) return i;
            return -1;
        }

        public bool IsCarrying(Transform holder) => CarriedIndex(holder) >= 0;

        public bool TryPickUp(Transform holder, Vector3 facing)
        {
            if (!Running || holder == null || IsCarrying(holder)) return false;
            int closest = -1;
            float distance = pickupReach * pickupReach;
            for (int i = 0; i < TotalCount; i++)
            {
                if (stored[i] || carriers[i] != null) continue;
                var crate = crates[i];
                float candidate = (crate.transform.TransformPoint(crate.center) - holder.position).sqrMagnitude;
                if (candidate > distance) continue;
                closest = i;
                distance = candidate;
            }
            if (closest < 0) return false;
            carriers[closest] = holder;
            crates[closest].enabled = false;
            Follow(closest, facing);
            return true;
        }

        public bool TryStore(Transform holder)
        {
            int load = CarriedIndex(holder);
            if (!Running || load < 0) return false;
            int closest = -1;
            float distance = unloadReach * unloadReach;
            for (int i = 0; i < bays.Length; i++)
            {
                if (occupied[i]) continue;
                Vector3 offset = bays[i].position - holder.position;
                if (Mathf.Abs(offset.y) > 2) continue;
                offset.y = 0;
                float candidate = offset.sqrMagnitude;
                if (candidate > distance) continue;
                closest = i;
                distance = candidate;
            }
            if (closest < 0) return false;
            occupied[closest] = stored[load] = true;
            carriers[load] = null;
            crates[load].transform.SetPositionAndRotation(bays[closest].position, bays[closest].rotation);
            // The bay is a staging surface outside the aisle. Keep its contents out of pawn physics.
            StoredCount++;
            if (IsOpen) shutter.SetActive(false);
            return true;
        }

        public void FollowCarrier(Transform holder, Vector3 facing)
        {
            int index = CarriedIndex(holder);
            if (Running && index >= 0) Follow(index, facing);
        }

        void Follow(int index, Vector3 facing)
        {
            facing.y = 0;
            if (facing.sqrMagnitude < .01f) facing = Vector3.forward;
            facing.Normalize();
            var crate = crates[index];
            var pose = Quaternion.LookRotation(facing);
            Vector3 center = carriers[index].position + facing * 1.5f + Vector3.up * .18f;
            crate.transform.SetPositionAndRotation(center - pose * crate.center, pose);
        }

        void Restore(int index)
        {
            var crate = crates[index];
            if (crate != null)
            {
                crate.transform.localPosition = homes[index];
                crate.transform.localRotation = homeRotations[index];
                crate.enabled = true;
            }
            carriers[index] = null;
        }

        public void ReturnCarried(Transform holder)
        {
            int index = CarriedIndex(holder);
            if (index >= 0) Restore(index);
        }

        public void ResetCrates()
        {
            if (carriers == null) return;
            runVersion = context != null ? context.RunVersion : 0;
            StoredCount = 0;
            for (int i = 0; i < TotalCount; i++)
            {
                stored[i] = occupied[i] = false;
                Restore(i);
            }
            if (shutter != null) shutter.SetActive(true);
        }

        void FixedUpdate()
        {
            if (carriers == null) return;
            if (context != null && runVersion != context.RunVersion) ResetCrates();
            for (int i = 0; i < carriers.Length; i++)
            {
                var carrier = carriers[i];
                if (!ReferenceEquals(carrier, null) && (carrier == null || !carrier.gameObject.activeInHierarchy))
                    Restore(i);
            }
        }

        void OnDisable() => ResetCrates();
    }
}
