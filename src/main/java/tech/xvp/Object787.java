package tech.xvp;

import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.atsuishio.superbwarfare.item.gun.GunItem;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;

public final class Object787 extends XvpVehicle {
    private static final double HALF_SPACING = 20.384 / 16;
    private static final EntityDataAccessor<Boolean> LAST_LEFT =
            SynchedEntityData.defineId(Object787.class, EntityDataSerializers.BOOLEAN);
    private int previousHatch, hatch;

    Object787(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || user.getVehicle() != this || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        return key.equals(getGunName(seat)) && switch (key) {
            case "Cannon", "Rocket" -> seat == 0;
            case "PassengerMachineGun" -> seat == 1;
            default -> false;
        };
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(LAST_LEFT, false);
    }

    @Override
    public void tick() {
        super.tick();
        previousHatch = hatch;
        hatch = Mth.clamp(hatch + (getNthEntity(1) != null && !isWreck() ? 1 : -1), 0, 8);
    }

    float commanderHatch(float partial) {
        return Mth.lerp(partial, previousHatch, hatch) / 8f;
    }

    boolean lastLeft() {
        return entityData.get(LAST_LEFT);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        if (getSeatIndex(passenger) != 1) return super.getZoomPos(passenger, partial);
        Vector3d eye = getPassengerWeaponStationBarrelTransform(partial)
                .transformPosition(0, 0.228, -0.282, new Vector3d());
        return new Vec3(eye.x, eye.y, eye.z);
    }

    public boolean fireAlternating(GunItem item, ShootParameters shot) {
        Vec3 center = shot.shootPosition;
        Vec3 forward = shot.shootDirection.normalize();
        Vec3 end = center.add(forward.scale(256));
        var block = level().clip(new ClipContext(center, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        var hit = ProjectileUtil.getEntityHitResult(level(), this, center, block.getLocation(),
                new AABB(center, block.getLocation()).inflate(1),
                target -> target.isPickable() && !target.isSpectator() && target.getRootVehicle() != this
                        && !(target instanceof Projectile));
        double distance = center.distanceTo(hit == null ? block.getLocation() : hit.getLocation());
        Vec3 focus = center.add(forward.scale(Math.max(6, distance)));
        Vector3d axis = getBarrelTransform(1).transformDirection(HALF_SPACING, 0, 0, new Vector3d());
        Vec3 offset = new Vec3(axis.x, axis.y, axis.z);
        boolean left = !lastLeft();
        boolean fired = shootFrom(item, shot, left ? center.add(offset) : center.subtract(offset), focus);
        if (fired && !level().isClientSide) entityData.set(LAST_LEFT, left);
        return fired;
    }

    private boolean shootFrom(GunItem item, ShootParameters shot, Vec3 muzzle, Vec3 focus) {
        var actual = new ShootParameters(shot.ammoSupplier, shot.shooter, shot.level,
                muzzle, focus.subtract(muzzle).normalize(), shot.data, shot.spread, shot.zoom,
                shot.targetEntityUUID, shot.targetPos);
        boolean fired = item.shootBullet(actual);
        if (fired) onRoundFired(actual);
        return fired;
    }
}
