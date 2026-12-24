// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import java.util.UUID;
import com.atsuishio.superbwarfare.data.vehicle.subdata.EngineType;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.atsuishio.superbwarfare.entity.vehicle.TurretWreckEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import com.atsuishio.superbwarfare.block.entity.ChargingStationBlockEntity;
import com.atsuishio.superbwarfare.block.entity.CreativeChargingStationBlockEntity;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;

/** Shares the servicing state and vehicle-specific camera rules across XVP vehicles. */
public class XvpVehicle extends VehicleEntity {
    private static final EntityDataAccessor<Boolean> SERVICING =
            SynchedEntityData.defineId(XvpVehicle.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> WIRE_BUSY =
            SynchedEntityData.defineId(XvpVehicle.class, EntityDataSerializers.BOOLEAN);

    boolean wireBusy() { return entityData.get(WIRE_BUSY); }
    void setWireBusy(boolean busy) { entityData.set(WIRE_BUSY, busy); }

    private static final int DOOR_TICKS = 30;
    private static final int SCAN_INTERVAL = 5;
    private static final int MISSES_TO_CLOSE = 2;
    private static final double MAX_PARKED_SPEED_SQUARED = 0.0025;

    private float doorTicks;
    private float previousDoorTicks;
    private int missedScans;

    public XvpVehicle(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(SERVICING, false);
        builder.define(WIRE_BUSY, false);
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) guidance.tick(this);
        if (!level().isClientSide) {
            updateServicing();
        }
        // Sync only the target. Reversing mid-animation continues from the current angle.
        previousDoorTicks = doorTicks;
        int direction = entityData.get(SERVICING) ? 1 : -1;
        doorTicks = Mth.clamp(doorTicks + direction, 0, DOOR_TICKS);
    }

    /** Returns the eased door travel from closed (0) to fully open (1). */
    float doorProgress(float partialTick) {
        float t = Mth.lerp(partialTick, previousDoorTicks, doorTicks) / DOOR_TICKS;
        return t * t * (3 - 2 * t);
    }

    boolean holdDoors() {
        return false;
    }

    private void updateServicing() {
        if (isWreck() || getDeltaMovement().lengthSqr() > MAX_PARKED_SPEED_SQUARED) {
            entityData.set(SERVICING, false);
            return;
        }
        // Stagger vehicles across ticks and tolerate one missed scan at a station boundary.
        if ((tickCount + getId()) % SCAN_INTERVAL != 0) {
            return;
        }
        if (inStationRange() || holdDoors()) {
            missedScans = 0;
            entityData.set(SERVICING, true);
        } else if (missedScans < MISSES_TO_CLOSE && ++missedScans == MISSES_TO_CLOSE) {
            entityData.set(SERVICING, false);
        }
    }

    /** Match SBW station bounds even at full charge, without forcing chunks to load. */
    private boolean inStationRange() {
        int normal = ChargingStationBlockEntity.CHARGE_RADIUS;
        int creative = CreativeChargingStationBlockEntity.CHARGE_RADIUS;
        AABB vehicle = getBoundingBox();
        AABB bounds = vehicle.inflate(Math.max(normal, creative) + 1);
        for (int x = Mth.floor(bounds.minX) >> 4; x <= (Mth.floor(bounds.maxX) >> 4); x++) {
            for (int z = Mth.floor(bounds.minZ) >> 4; z <= (Mth.floor(bounds.maxZ) >> 4); z++) {
                var chunk = level().getChunkSource().getChunkNow(x, z);
                if (chunk == null) {
                    continue;
                }
                for (var block : chunk.getBlockEntities().values()) {
                    int radius = block instanceof CreativeChargingStationBlockEntity ? creative
                            : block instanceof ChargingStationBlockEntity ? normal : -1;
                    if (radius >= 0 && !block.isRemoved()
                            && new AABB(block.getBlockPos()).inflate(radius).intersects(vehicle)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    protected boolean ready(LivingEntity user, String key) {
        return true;
    }

    boolean groundLockOnly() {
        return this instanceof Zbd100 || this instanceof Kf51 || getType() == XvpMod.BORSUK.get();
    }

    boolean requiresGuidedLock(String key) {
        return groundLockOnly() && "Missile".equals(key)
                || this instanceof Zbd100 && "SwarmDrone".equals(key);
    }

    boolean guidedTarget(Entity target) {
        if (target == null || !target.isAlive() || target.getRootVehicle() == this
                || target instanceof TurretWreckEntity || target.distanceToSqr(this) > 512 * 512) return false;
        Entity root = target.getRootVehicle();
        if (root instanceof VehicleEntity vehicle) {
            if (vehicle.isWreck()) return false;
            if (!groundLockOnly()) return true;
            VehicleType type = vehicle.getVehicleType();
            EngineType engine = vehicle.computed().getEngineType();
            if (type == VehicleType.HELICOPTER || type == VehicleType.AIRPLANE
                    || type == VehicleType.DRONE || type == VehicleType.AIRSHIP
                    || engine == EngineType.HELICOPTER || engine == EngineType.AIRCRAFT
                    || engine == EngineType.AIRSHIP) return false;
        }
        return !groundLockOnly() || SeekTool.IN_HEIGHT_RANGE.test(root, 0.0, 2.0);
    }

    boolean validLock(String key, Entity target) {
        return guidedTarget(target);
    }

    final Guidance guidance = new Guidance();

    boolean assistedTarget(Entity target) {
        return guidedTarget(target) && !(target instanceof net.minecraft.world.entity.projectile.Projectile)
                && distanceToSqr(target.getBoundingBox().getCenter()) <= 264 * 264;
    }

    boolean assisted(String key) {
        return "DriverMissile".equals(key) && (this instanceof OspreyHawk || this instanceof Comanche
                || getType() == XvpMod.MI_35M.get())
                || "Missile".equals(key) && getType() == XvpMod.KURGANETS.get();
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return user != null && !guidance.busy(this, getGunName(getSeatIndex(user))) && super.canShoot(user);
    }

    private boolean permitsShot(LivingEntity user, String key, UUID lock, Vec3 point) {
        if (!ready(user, key) || guidance.busy(this, key)) return false;
        if (assisted(key)) return user != null && user.getVehicle() == this
                && key.equals(getGunName(getSeatIndex(user))) && guidance.reserve(this);
        if (!requiresGuidedLock(key)) return true;
        if (!(level() instanceof ServerLevel server) || user == null || !key.equals(getGunName(getSeatIndex(user)))) return false;
        Entity target = lock == null ? null : server.getEntity(lock);
        return target != null && validLock(key, target);
    }

    @Override
    public void vehicleShoot(LivingEntity user, UUID lock, Vec3 position) {
        if (permitsShot(user, getGunName(getSeatIndex(user)), lock, position)) {
            super.vehicleShoot(user, lock, position);
        }
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, UUID lock, Vec3 position) {
        if (permitsShot(user, key, lock, position)) super.vehicleShoot(user, key, lock, position);
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, Vec3 position) {
        if (permitsShot(user, key, null, position)) super.vehicleShoot(user, key, position);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partialTick) {
        // Seat 1 uses the cockpit at normal zoom and a barrel-relative sight when aiming.
        if (getType() == XvpMod.MI_35M.get() && getSeatIndex(passenger) == 1) {
            Vector3d sight = getBarrelTransform(partialTick)
                    .transformPosition(0, 0.09, 1.41, new Vector3d());
            return new Vec3(sight.x, sight.y, sight.z);
        }
        return super.getZoomPos(passenger, partialTick);
    }
}
