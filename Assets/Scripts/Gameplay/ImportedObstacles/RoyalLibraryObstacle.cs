using ChessFight.Gameplay;
using UnityEngine;

namespace ChessFight.ProtectKing
{
    // The library also has obstacles driven by occupancy and player input.
    public abstract class RoyalLibraryObstacle : Obstacle { }

    // Rigidbody transport is shared while concrete obstacle classes supply the pose and tuning.
    public abstract class RoyalLibraryMotion : RoyalLibraryObstacle
    {
        Rigidbody body;
        ImportedMovingSurface surface;
        protected Vector3 Origin { get; private set; }
        protected Quaternion RestRotation { get; private set; }
        public virtual float KnockbackForce => 0f;
        public virtual float UpwardForce => 0f;
        public virtual float HitCooldown => .35f;

        protected virtual Rigidbody MotionBody => GetComponent<Rigidbody>();

        protected virtual void Awake()
        {
            body = MotionBody;
            if (body == null) body = gameObject.AddComponent<Rigidbody>();
            body.isKinematic = true; body.useGravity = false;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            body.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;
            Origin = body.position; RestRotation = body.rotation;
            ImportedMovingSurface.Bind(body, Evaluate, () => isActiveAndEnabled);
            surface = body.GetComponent<ImportedMovingSurface>();
            var first = Evaluate(SharedTime); body.position = first.position; body.rotation = first.rotation;
        }

        protected abstract Pose Evaluate(double time);

        protected void FixedUpdate()
        {
            var pose = Evaluate(SharedTime);
            body.MovePosition(pose.position); body.MoveRotation(pose.rotation);
        }

        public Vector3 PointVelocity(Vector3 point) => surface != null ? surface.PointVelocity(point) : Vector3.zero;

        protected Vector3 TranslationAxis(Vector3 axis, bool local)
        {
            var unit = axis.sqrMagnitude > .001f ? axis.normalized : Vector3.right;
            return local ? RestRotation * unit : unit;
        }

        protected static float Wave(double time, float period, float phase) =>
            (float)System.Math.Sin((time / System.Math.Max(.5f, period) + phase) % 1 * System.Math.PI * 2);
    }
}
