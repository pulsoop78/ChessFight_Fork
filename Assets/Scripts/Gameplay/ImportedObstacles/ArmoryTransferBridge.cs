using ChessFight.Gameplay;
using UnityEngine;

namespace ChessFight.ProtectKing
{
    // StateDrivenMover: a once-per-run shortcut on the offline armory clock.
    public sealed class ArmoryTransferBridge : Obstacle
    {
        [SerializeField] ArmoryCourseContext context;
        [SerializeField] BoxCollider arrival;
        [SerializeField] Transform deck;
        [SerializeField] Transform alignedPose;
        [SerializeField] GameObject walkableColliders;
        [SerializeField] GameObject[] barriers;
        [SerializeField, Min(.2f)] float slideSeconds = 5;
        [SerializeField, Min(.2f)] float liftSeconds = 1;

        readonly Collider[] arrivals = new Collider[128];
        Vector3 storedPosition;
        double startedAt;
        int runVersion;
        bool started;
        public bool IsOpen { get; private set; }
        public bool IsDeploying => started && !IsOpen;

        void Awake()
        {
            if (context == null || arrival == null || deck == null || alignedPose == null || walkableColliders == null)
            {
                enabled = false;
                return;
            }
            storedPosition = deck.localPosition;
            ResetBridge();
        }

        void ResetBridge()
        {
            runVersion = context.RunVersion;
            started = false;
            SetOpen(false);
            deck.localPosition = storedPosition;
        }

        void FixedUpdate()
        {
            if (context.RunVersion != runVersion) ResetBridge();
            if (!context.Running || ObstacleClock.Shared || IsOpen) return;
            if (!started)
            {
                if (!HasArrival()) return;
                started = true;
                startedAt = context.Now;
            }

            float slide = Mathf.Max(.2f, slideSeconds);
            float lift = Mathf.Max(.2f, liftSeconds);
            float elapsed = (float)(context.Now - startedAt);
            Vector3 target = alignedPose.localPosition;
            Vector3 lowered = new Vector3(target.x, storedPosition.y, target.z);
            deck.localPosition = elapsed < slide
                ? Vector3.Lerp(storedPosition, lowered, Mathf.SmoothStep(0, 1, elapsed / slide))
                : Vector3.Lerp(lowered, target, Mathf.SmoothStep(0, 1, (elapsed - slide) / lift));
            if (elapsed >= slide + lift)
            {
                deck.localPosition = target;
                SetOpen(true);
            }
        }

        bool HasArrival()
        {
            Vector3 scale = arrival.transform.lossyScale;
            Vector3 half = arrival.size * .5f;
            Vector3 extents = Vector3.Scale(half, new Vector3(Mathf.Abs(scale.x), Mathf.Abs(scale.y), Mathf.Abs(scale.z)));
            int count = Physics.OverlapBoxNonAlloc(arrival.transform.TransformPoint(arrival.center), extents,
                arrivals, arrival.transform.rotation, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                var actor = ImportedObstacleActor.Find(arrivals[i]);
                if (actor == null || !actor.CanReceiveObstacle) continue;
                Vector3 point = arrival.transform.InverseTransformPoint(actor.Position) - arrival.center;
                if (Mathf.Abs(point.x) <= half.x && Mathf.Abs(point.y) <= half.y && Mathf.Abs(point.z) <= half.z)
                    return true;
            }
            return false;
        }

        void SetOpen(bool open)
        {
            IsOpen = open;
            walkableColliders.SetActive(open);
            if (barriers == null) return;
            foreach (var barrier in barriers)
                if (barrier != null) barrier.SetActive(!open);
        }
    }
}
