// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.tools.SeekTool;
import net.minecraft.world.entity.Entity;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

/** Crew occupancy controls the weapons. Terrain clearance only affects the client model. */
final class Comanche extends XvpVehicle {
    private static final EntityDataAccessor<Byte> BAY =
            SynchedEntityData.defineId(Comanche.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Byte> GUN =
            SynchedEntityData.defineId(Comanche.class, EntityDataSerializers.BYTE);
    static final int BAY_TICKS = 32;
    static final int GUN_TICKS = 48;
    static final int GEAR_TICKS = 48;
    private int gear = -1, oldGear, oldBay, oldGun, bay, gun;
    private boolean lowering;

    Comanche(EntityType<?> type, Level level) {
        super(type, level);
    }

    boolean hasStubWings() {
        return getType() == XvpMod.COMANCHE_BEAST.get();
    }

    @Override
    public ItemStack getPickResult() {
        return hasStubWings() ? ItemStack.EMPTY : super.getPickResult();
    }

    @Override
    public InteractionResult onCrowbarInteract(ItemStack stack, Player player, InteractionHand hand) {
        if (hasStubWings() && player.isShiftKeyDown()) return InteractionResult.FAIL;
        return super.onCrowbarInteract(stack, player, hand);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(BAY, (byte) 0);
        builder.define(GUN, (byte) 0);
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            oldBay = bay;
            oldGun = gun;
            bay = entityData.get(BAY);
            gun = entityData.get(GUN);
            updateGear();
            return;
        }
        boolean gunner = !isWreck() && getNthEntity(1) != null;
        boolean crew = gunner || (!isWreck() && getNthEntity(0) != null);
        entityData.set(BAY, (byte) Mth.clamp(entityData.get(BAY) + (crew ? 1 : -1), 0, BAY_TICKS));
        entityData.set(GUN, (byte) Mth.clamp(entityData.get(GUN) + (gunner ? 1 : -1), 0, GUN_TICKS));
    }

    private void updateGear() {
        int surface = level().getHeight(Heightmap.Types.MOTION_BLOCKING, getBlockX(), getBlockZ());
        double height = getY() - surface;
        if (height <= 8) lowering = true;
        if (height >= 12) lowering = false;
        if (gear < 0) gear = lowering ? GEAR_TICKS : 0;
        oldGear = gear;
        gear = Mth.clamp(gear + (lowering ? 1 : -1), 0, GEAR_TICKS);
    }

    float gear(float partial) {
        return gear < 0 ? GEAR_TICKS : Mth.lerp(partial, oldGear, gear);
    }

    float bay(float partial) {
        return Mth.lerp(partial, oldBay, bay);
    }

    float gun(float partial) {
        return Mth.lerp(partial, oldGun, gun);
    }

    @Override
    boolean requiresGuidedLock(String key) {
        return "DriverMissile".equals(key) || "AirMissile".equals(key);
    }

    @Override
    boolean validLock(String key, Entity target) {
        return guidedTarget(target) && (!"AirMissile".equals(key)
                || SeekTool.IN_HEIGHT_RANGE.test(target.getRootVehicle(), 3.0, Double.MAX_VALUE));
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 1 || !key.equals(getGunName(seat))) return false;
        return switch (key) {
            case "Rocket" -> hasStubWings() && seat == 0;
            case "Cannon" -> seat == 1 && entityData.get(GUN) == GUN_TICKS;
            case "DriverMissile" -> entityData.get(BAY) == BAY_TICKS;
            case "AirMissile" -> hasStubWings();
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return user != null && ready(user, getGunName(getSeatIndex(user))) && super.canShoot(user);
    }
}
