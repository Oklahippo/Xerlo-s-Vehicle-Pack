package tech.xvp;

import com.atsuishio.superbwarfare.data.gun.GunProp;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.api.distmarker.OnlyIn;
import org.joml.Vector3d;

final class Kf51 extends XvpVehicle {
    private static final EntityDataAccessor<Byte> LAUNCHER =
            SynchedEntityData.defineId(Kf51.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Float> LOADER =
            SynchedEntityData.defineId(Kf51.class, EntityDataSerializers.FLOAT);
    private static final int DEPLOY = 36;
    private int previousLauncher, launcher;
    private float previousLoader, loader;

    Kf51(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(LAUNCHER, (byte) 0);
        builder.define(LOADER, 0f);
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) {
            boolean deploy = !isWreck() && getNthEntity(0) != null && "Missile".equals(getGunName(0));
            int next = entityData.get(LAUNCHER) + (deploy ? 1 : -1);
            entityData.set(LAUNCHER, (byte) Mth.clamp(next, 0, DEPLOY));
            var gun = getGunData("Cannon");
            float progress = 0;
            if (!isWreck() && gun != null && gun.reloading()) {
                int duration = Math.max(1, gun.get(GunProp.EMPTY_RELOAD_TIME));
                progress = Mth.clamp(1f - (gun.reload.time() - 1f) / duration, 0, 1);
            }
            entityData.set(LOADER, progress);
        }
        previousLauncher = launcher;
        launcher = entityData.get(LAUNCHER);
        previousLoader = loader;
        loader = entityData.get(LOADER);
        if (loader < previousLoader || tickCount == 1) previousLoader = loader;
    }

    float launchProgress(float partial) {
        return Mth.lerp(partial, previousLauncher, launcher) / DEPLOY;
    }

    float reloadProgress(float partial) {
        return Mth.lerp(partial, previousLoader, loader);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 1 || !key.equals(getGunName(seat))) return false;
        return switch (key) {
            case "Cannon", "MachineGun" -> seat == 0;
            case "Missile" -> seat == 0 && entityData.get(LAUNCHER) == DEPLOY;
            case "PassengerMachineGun" -> seat == 1;
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return user != null && ready(user, getGunName(getSeatIndex(user))) && super.canShoot(user);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        if (getSeatIndex(passenger) == 1) {
            Vector3d eye = getPassengerWeaponStationBarrelTransform(partial)
                    .transformPosition(-0.435, 0.04, 0.4, new Vector3d());
            return new Vec3(eye.x, eye.y, eye.z);
        }
        return super.getZoomPos(passenger, partial);
    }

    @Override
    @OnlyIn(Dist.CLIENT)
    public Vec3 getCameraPosition(float partial, Player player, boolean zoom, boolean firstPerson) {
        if (getSeatIndex(player) == 2 && Client.panorama()) return getZoomPos(player, partial);
        return super.getCameraPosition(partial, player, zoom, firstPerson);
    }
}
