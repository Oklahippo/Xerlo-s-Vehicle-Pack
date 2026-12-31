package tech.xvp;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.AerialBombEntity;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.init.ModItems;
import com.atsuishio.superbwarfare.resource.model.ProjectileModelReloadListener;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

final class GuidedBomb extends AerialBombEntity implements BasicGeoProjectileEntity {
    static final int RANGE = 512;
    private static final double STEER_PER_TICK = .085;
    private static final double MAX_DRIFT = 1.1;
    static final int RANGE_SQR = RANGE * RANGE;
    record Target(UUID vehicle, Vec3 point) {}
    private Target target;
    private Vec3 drift = Vec3.ZERO;

    GuidedBomb(EntityType<? extends GuidedBomb> type, Level level) {
        super(type, level);
    }

    static boolean groundVehicle(Entity entity) {
        if (!(entity instanceof VehicleEntity vehicle) || !vehicle.isAlive() || vehicle.isWreck()
                || vehicle.isPassenger()) return false;
        boolean ground = switch (vehicle.getVehicleType()) {
            case TANK, APC, AA, CAR, ARTILLERY -> true;
            case SPECIAL -> switch (vehicle.computed().getEngineType()) {
                case TRACK, WHEEL -> true;
                default -> false;
            };
            default -> false;
        };
        if (!ground) return false;
        // SBW starts scanning below getOnPos(), missing the deck of a one-block bridge.
        // Only inspect loaded terrain, then retain SBW's existing height tolerance.
        var surface = vehicle.getOnPos();
        var world = vehicle.level();
        if (world.hasChunkAt(surface) && !world.getBlockState(surface).getCollisionShape(world, surface).isEmpty()) {
            return true;
        }
        return SeekTool.IN_HEIGHT_RANGE.test(vehicle, 0.0, 2.0);
    }

    @Override
    public void shoot(double lateral, double vertical, double forward, float speed, float spread) {
        super.shoot(lateral, vertical, forward, speed, spread);
        if (level() instanceof ServerLevel && getOwner() != null && getOwner().getVehicle() instanceof F35B jet) {
            target = jet.releaseTarget(getOwner(), getType() == XvpMod.SDB2.get());
        }
    }

    @Override
    public void tick() {
        if (target != null && level() instanceof ServerLevel server && !isInWater()) {
            if (target.vehicle != null) {
                Entity tracked = server.getEntity(target.vehicle);
                target = groundVehicle(tracked) ? new Target(target.vehicle, tracked.getBoundingBox().getCenter())
                        : new Target(null, target.point);
            }
            if (getY() > target.point.y && getDeltaMovement().y <= 0) correctDrift();
        }
        super.tick();
    }

    private void correctDrift() {
        Vec3 motion = getDeltaMovement();
        double height = getY() - target.point.y;
        double fall = -motion.y;
        double remaining = 1;
        while (fall < height && remaining < 160) {
            // The impact can occur partway through a tick, especially on low passes.
            double step = remaining * getCustomGravity() - motion.y;
            if (fall + step >= height) {
                remaining += (height - fall) / step;
                break;
            }
            fall += step;
            remaining++;
        }
        Vec3 error = position().vectorTo(target.point).scale(1 / remaining).subtract(motion).multiply(1, 0, 1);
        Vec3 next = limit(drift.add(limit(error, STEER_PER_TICK)), MAX_DRIFT);
        double glide = motion.dot(error) > 0 && error.horizontalDistance() > .18
                ? Math.min(-motion.y, getCustomGravity() * .3) : 0;
        setDeltaMovement(motion.add(next.subtract(drift)).add(0, glide, 0));
        drift = next;
    }

    private static Vec3 limit(Vec3 value, double maximum) {
        return value.lengthSqr() > maximum * maximum ? value.normalize().scale(maximum) : value;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (target == null) return;
        CompoundTag data = new CompoundTag();
        if (target.vehicle != null) data.putUUID("Vehicle", target.vehicle);
        data.putDouble("X", target.point.x);
        data.putDouble("Y", target.point.y);
        data.putDouble("Z", target.point.z);
        data.putDouble("DriftX", drift.x);
        data.putDouble("DriftZ", drift.z);
        tag.put("XvpDrop", data);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        target = null;
        drift = Vec3.ZERO;
        if (!tag.contains("XvpDrop")) return;
        var data = tag.getCompound("XvpDrop");
        target = new Target(data.hasUUID("Vehicle") ? data.getUUID("Vehicle") : null,
                new Vec3(data.getDouble("X"), data.getDouble("Y"), data.getDouble("Z")));
        drift = new Vec3(data.getDouble("DriftX"), 0, data.getDouble("DriftZ"));
    }

    @Override
    public Item getDefaultItem() {
        return getType() == XvpMod.SDB2.get() ? ModItems.SMALL_AERIAL_BOMB.get() : super.getDefaultItem();
    }

    ResourceLocation asset(String folder, String extension) {
        String id = getType() == XvpMod.SDB2.get() ? "sc_50" : "mk_82";
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", folder + "/bedrock/projectile/" + id + extension);
    }

    @Override public float getMaxHealth() { return getType() == XvpMod.SDB2.get() ? 25 : 50; }
    @Override public ResourceLocation getModel() { return asset("models", ".geo.json"); }
    @Override public ResourceLocation getAnimation() { return null; }
    @Override public BasicProjectileAnimationInstance<?> getAnimationInstance() { return null; }
    @Override public ResourceLocation getEmissiveTexture() { return null; }
    @Override public int getHiddenTicks() { return 0; }
    @Override public int getFlareHiddenTicks() { return 3; }

    @Override
    public BakedModelInstance getModelInstance() {
        var model = ProjectileModelReloadListener.INSTANCE.getModel(getModel());
        return model == null ? null : model.createInstance();
    }
}
