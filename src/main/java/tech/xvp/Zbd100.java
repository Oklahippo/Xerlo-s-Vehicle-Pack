// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.data.vehicle.subdata.EngineType;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.tools.SeekTool;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;

/** The four operators share two physical magazines and one launch cover. */
final class Zbd100 extends XvpVehicle {
    private static final EntityDataAccessor<Byte> LID = counter();
    private static final EntityDataAccessor<Byte> LEFT = counter();
    private static final EntityDataAccessor<Byte> RIGHT = counter();
    private static final int LID_TICKS = 28;
    private static final int DEPLOY_TICKS = 109;
    private int lastLid, lastLeft, lastRight;
    private int lid, left, right;

    private static EntityDataAccessor<Byte> counter() {
        return SynchedEntityData.defineId(Zbd100.class, EntityDataSerializers.BYTE);
    }

    Zbd100(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(LID, (byte) 0);
        builder.define(LEFT, (byte) 0);
        builder.define(RIGHT, (byte) 0);
    }

    private boolean missileSelected() {
        for (int seat = 1; seat <= 4; seat++) {
            if (getNthEntity(seat) != null && "Missile".equals(getGunName(seat))) {
                return true;
            }
        }
        return false;
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) {
            int count = isWreck() ? 0 : getAmmoCount("SwarmDrone");
            advance(LID, !isWreck() && missileSelected(), LID_TICKS);
            advance(LEFT, count >= 1, DEPLOY_TICKS);
            advance(RIGHT, count >= 2, DEPLOY_TICKS);
        }
        lastLeft = left;
        lastRight = right;
        lastLid = lid;
        left = entityData.get(LEFT);
        right = entityData.get(RIGHT);
        lid = entityData.get(LID);
    }

    private void advance(EntityDataAccessor<Byte> key, boolean opening, int end) {
        int next = entityData.get(key) + (opening ? 1 : -1);
        entityData.set(key, (byte) Mth.clamp(next, 0, end));
    }

    float travel(String action, String bone, float partialTick) {
        if (action.equals("vls_open")) {
            return Mth.lerp(partialTick, lastLid, lid);
        }
        return bone.contains("_L") ? Mth.lerp(partialTick, lastLeft, left)
                : Mth.lerp(partialTick, lastRight, right);
    }

    @Override
    boolean guidedTarget(Entity target) {
        if (!super.guidedTarget(target)) return false;
        Entity root = target.getRootVehicle();
        if (root instanceof VehicleEntity vehicle) {
            VehicleType type = vehicle.getVehicleType();
            EngineType engine = vehicle.computed().getEngineType();
            if (type == VehicleType.HELICOPTER || type == VehicleType.AIRPLANE
                    || type == VehicleType.DRONE || type == VehicleType.AIRSHIP
                    || engine == EngineType.HELICOPTER || engine == EngineType.AIRCRAFT
                    || engine == EngineType.AIRSHIP) return false;
        }
        return SeekTool.IN_HEIGHT_RANGE.test(root, 0.0, 2.0);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 4 || !key.equals(getGunName(seat))) return false;
        if (seat == 0) return key.equals("Cannon") || key.equals("MachineGun");
        return switch (key) {
            case "Missile" -> entityData.get(LID) == LID_TICKS;
            case "SwarmDrone" -> entityData.get(getAmmoCount(key) == 2 ? RIGHT : LEFT) == DEPLOY_TICKS;
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return user != null && ready(user, getGunName(getSeatIndex(user))) && super.canShoot(user);
    }
}
