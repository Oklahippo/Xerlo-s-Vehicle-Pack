// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.entity.vehicle.PrismTankEntity;
import java.util.UUID;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;

/** SBW dispatches ray impacts and the energy HUD through PrismTankEntity. */
public final class Ly1 extends PrismTankEntity {
    private static final EntityDataAccessor<Boolean> SERVICING =
            SynchedEntityData.defineId(Ly1.class, EntityDataSerializers.BOOLEAN);
    private final ServiceDoors doors = new ServiceDoors(this, SERVICING);

    // SBW declares the constructor with an invariant EntityType<PrismTankEntity>.
    @SuppressWarnings("unchecked")
    Ly1(EntityType<?> type, Level level) {
        super((EntityType<PrismTankEntity>) type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(SERVICING, false);
    }

    @Override
    public void tick() {
        super.tick();
        doors.tick();
    }

    float doorProgress(float partialTick) {
        return doors.doorProgress(partialTick);
    }

    // Legacy Forge callers still query these two methods directly.
    @Override
    public float getWheelMaxHealth() { return getLeftWheelMaxHealth(); }

    @Override
    public float getEngineMaxHealth() { return getMainEngineMaxHealth(); }

    private boolean driver(LivingEntity user) {
        return user != null && user == getNthEntity(0) && !isWreck();
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return driver(user) && super.canShoot(user);
    }

    @Override
    public void vehicleShoot(LivingEntity user, UUID lock, Vec3 position) {
        if (driver(user)) super.vehicleShoot(user, lock, position);
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, UUID lock, Vec3 position) {
        if (driver(user) && "Laser".equals(key)) super.vehicleShoot(user, key, lock, position);
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, Vec3 position) {
        if (driver(user) && "Laser".equals(key)) super.vehicleShoot(user, key, position);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        if (getSeatIndex(passenger) != 0) return super.getZoomPos(passenger, partial);
        // Centre of the upper optic (-0.8, 75, -43.2) in the source, 0.05 blocks ahead of its glass.
        Vector3d eye = getBarrelTransform(partial).transformPosition(.05, .7625, 1.0375, new Vector3d());
        return new Vec3(eye.x, eye.y, eye.z);
    }
}
