// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import java.util.UUID;
import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.atsuishio.superbwarfare.data.vehicle.subdata.EngineType;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.atsuishio.superbwarfare.entity.vehicle.TurretWreckEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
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

    private final ServiceDoors doors = new ServiceDoors(this, SERVICING);
    static final byte MAIN_FIRE = 101, COAX_FIRE = 102, STATION_FIRE = 103, RIGHT_FIRE = 104;
    private final int[] lastFire = {-100, -100, -100, -100};
    final FireMotion fire = new FireMotion();
    private float spin, spinRate;

    public final void onRoundFired(ShootParameters shot) {
        if (!(level() instanceof ServerLevel server)) return;
        byte event;
        if (shot.data == getGunData("Cannon")) {
            event = this instanceof Object787 twin && twin.lastLeft() ? RIGHT_FIRE : MAIN_FIRE;
        } else if (shot.data == getGunData("MachineGun")) event = COAX_FIRE;
        else if (shot.data == getGunData("PassengerMachineGun")) event = STATION_FIRE;
        else return;
        if (lastFire[event - MAIN_FIRE] == tickCount) return;
        lastFire[event - MAIN_FIRE] = tickCount;
        server.broadcastEntityEvent(this, event);
    }

    @Override
    public void handleEntityEvent(byte event) {
        if (event >= MAIN_FIRE && event <= RIGHT_FIRE) {
            fire.trigger(event, tickCount, lastFire[event - MAIN_FIRE]);
            lastFire[event - MAIN_FIRE] = tickCount;
        } else {
            super.handleEntityEvent(event);
        }
    }

    float cannonSpin(float partial) {
        return spin + partial * spinRate;
    }

    public XvpVehicle(EntityType<?> type, Level level) {
        super(type, level);
    }

    private boolean commandOnly() {
        return getType() == XvpMod.COMANCHE_BEAST.get() || getType() == XvpMod.MV75.get()
                || getType() == XvpMod.M1E3.get();
    }

    @Override
    public ItemStack getPickResult() {
        return commandOnly() ? ItemStack.EMPTY : super.getPickResult();
    }

    @Override
    public InteractionResult onCrowbarInteract(ItemStack stack, Player player, InteractionHand hand) {
        if (player.isShiftKeyDown() && commandOnly()) return InteractionResult.FAIL;
        return super.onCrowbarInteract(stack, player, hand);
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
        else if (this instanceof Comanche || this instanceof ArmedTiltrotor) {
            spin = (spin + spinRate) % 360;
            spinRate = tickCount - lastFire[0] <= 3 ? Math.min(72, spinRate + 24) : Math.max(0, spinRate - 6);
        }
        doors.tick();
    }

    float doorProgress(float partialTick) {
        return doors.doorProgress(partialTick);
    }

    boolean holdDoors() {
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
        return guidedTarget(target) && !(target instanceof net.minecraft.world.entity.Mob)
                && !(target instanceof net.minecraft.world.entity.projectile.Projectile)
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
                    .transformPosition(0, 0.29, 0.82, new Vector3d());
            return new Vec3(sight.x, sight.y, sight.z);
        }
        return super.getZoomPos(passenger, partialTick);
    }
}
