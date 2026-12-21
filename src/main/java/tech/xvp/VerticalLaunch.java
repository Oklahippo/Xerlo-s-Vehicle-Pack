// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

abstract class VerticalLaunch extends MissileProjectile implements BasicGeoProjectileEntity {
    private final int liftTicks;

    VerticalLaunch(EntityType<? extends VerticalLaunch> type, Level level, int liftTicks, float speed) {
        super(type, level);
        this.liftTicks = liftTicks;
        setVelocity(speed);
    }

    @Override
    public void shoot(double x, double y, double z, float velocity, float inaccuracy) {
        setVelocity(velocity);
        setDeltaMovement(0, velocity * 0.5, 0);
        faceMotion();
        xRotO = getXRot();
        yRotO = getYRot();
    }

    abstract Vec3 approach(Vec3 offset);

    float pitch(double angle) {
        return (float) angle;
    }

    private void faceMotion() {
        Vec3 motion = getDeltaMovement();
        double horizontal = motion.horizontalDistance();
        if (horizontal > 0.001) {
            setYRot((float) Math.toDegrees(Math.atan2(-motion.x, motion.z)));
        }
        setXRot(pitch(Math.toDegrees(Math.atan2(-motion.y, horizontal))));
    }

    @Override
    public void tick() {
        if (!level().isClientSide) {
            int age = getSyncedTick();
            if (age < liftTicks) {
                setDeltaMovement(0, getVelocity() * (0.5 + 0.5 * age / liftTicks), 0);
            } else {
                steer();
            }
        }
        faceMotion();
        super.tick();
    }

    private void steer() {
        var target = EntityFindUtil.findEntity(level(), getTargetUUID());
        Vec3 point = target == null ? getTargetPos() : target.getBoundingBox().getCenter();
        if (point == null) {
            setLostTargetTick(getLostTargetTick() + 1);
            return;
        }
        setLostTargetTick(0);
        Vec3 offset = point.subtract(position());
        Vec3 desired = approach(offset).normalize();
        double blend = Mth.clamp((getSyncedTick() - liftTicks + 1) / 10.0, 0, 1);
        Vec3 direction = getDeltaMovement().normalize().lerp(desired, blend).normalize();
        setDeltaMovement(direction.scale(getVelocity()));
    }

    @Override public ResourceLocation getModel() { return BasicGeoProjectileEntity.DefaultImpls.getModel(this); }
    @Override public ResourceLocation getAnimation() { return null; }
    @Override public ResourceLocation getEmissiveTexture() { return null; }
    @Override public BasicProjectileAnimationInstance<?> getAnimationInstance() { return null; }
    @Override public int getHiddenTicks() { return 0; }
    @Override public int getFlareHiddenTicks() { return 3; }
    @Override public BakedModelInstance getModelInstance() { return BasicGeoProjectileEntity.DefaultImpls.getModelInstance(this); }
}
