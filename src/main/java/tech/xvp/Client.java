// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/** Keeps renderer registration and all Minecraft client types on the physical client. */
@EventBusSubscriber(modid = XvpMod.ID, value = Dist.CLIENT)
public final class Client {
    private Client() {}

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(XvpMod.MI_35M.get(), Moving::new);
        event.registerEntityRenderer(XvpMod.BORSUK.get(), ctx -> new Tracks(ctx, Tracks.BORSUK));
        event.registerEntityRenderer(XvpMod.KURGANETS.get(), ctx -> new Tracks(ctx, Tracks.KURGANETS));
    }

    /** Adds door and store animations after SBW applies its turret and recoil transforms. */
    private static class Moving extends BasicVehicleRenderer {
        private static final String[] PANES = {
            "pane_glass_front", "pane_glass_rear", "pane_nose_hatch", "pane_pilot_hatch"
        };

        Moving(EntityRendererProvider.Context context) {
            super(context);
        }

        /** SBW preserves move_ bones during baking. Angles here use model-local degrees. */
        private static void rotate(VehicleModelInstance model, String name, float x, float y, float z) {
            var bone = model.getBone("move_" + name);
            if (bone != null) {
                bone.rotation.rotateXYZ(x * Mth.DEG_TO_RAD, y * Mth.DEG_TO_RAD, z * Mth.DEG_TO_RAD);
            }
        }

        private static void show(VehicleModelInstance model, String name, boolean visible) {
            var bone = model.getBone("move_" + name);
            if (bone != null) {
                bone.visible = visible;
            }
        }

        /** SBW fires index ammo - 1. Each visible bone must match the same ShootPos index. */
        private static void stores(VehicleModelInstance model, String prefix, int capacity, int ammo) {
            for (int i = 0; i < capacity; i++) {
                show(model, prefix + i, i < ammo);
            }
        }

        @Override
        public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance model,
                                             PoseStack stack, float yaw, float partialTick) {
            super.transformCustomModelPart(entity, model, stack, yaw, partialTick);
            if (!(entity instanceof XvpVehicle vehicle)) {
                return;
            }
            float open = vehicle.doorProgress(partialTick);
            if (vehicle.getType() == XvpMod.MI_35M.get()) {
                animateHelicopter(vehicle, model, partialTick, open);
            } else if (vehicle.getType() == XvpMod.KURGANETS.get()) {
                stores(model, "round", 4, vehicle.getAmmoCount("Missile"));
                // The inset door travels with its parent ramp. The rear roof hatch stays shut.
                rotate(model, "rear_ramp", 110 * open, 0, 0);
                rotate(model, "driver_hatch", 0, 0, 88 * open);
                rotate(model, "commander_hatch", 0, 0, -88 * open);
            } else if (vehicle.getType() == XvpMod.BORSUK.get()) {
                stores(model, "round", 2, vehicle.getAmmoCount("Missile"));
                rotate(model, "ramp", 123 * open, 0, 0);
                rotate(model, "driver_lid", 95 * open, 0, 0);
            }
        }

        private static void animateHelicopter(XvpVehicle vehicle, VehicleModelInstance model,
                                              float partialTick, float open) {
            if (!vehicle.isWreck()) {
                float angle = Mth.lerp(partialTick, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
                var main = model.getBone("move_propeller");
                var tail = model.getBone("move_tailPropeller");
                if (main != null) {
                    main.rotation.rotateY(angle);
                }
                if (tail != null) {
                    tail.rotation.rotateX(6 * angle);
                }
            }
            // Both crew seats share the DriverMissile magazine.
            stores(model, "round", 8, vehicle.getAmmoCount("DriverMissile"));
            stores(model, "rocket", 40, vehicle.getAmmoCount("Rocket"));

            Minecraft client = Minecraft.getInstance();
            boolean inside = client.player != null && client.player.getVehicle() == vehicle
                    && client.options.getCameraType().isFirstPerson();
            for (String pane : PANES) {
                show(model, pane, !inside);
            }
            rotate(model, "door_upper_port", 0, 0, 103 * open);
            rotate(model, "door_lower_port", 0, 0, -125 * open);
            rotate(model, "door_upper_starboard", 0, 0, -103 * open);
            rotate(model, "door_lower_starboard", 0, 0, 125 * open);
            rotate(model, "nose_hatch", 0, 0, -66 * open);
            rotate(model, "pilot_hatch", 0, 65 * open, 0);
        }
    }

    /** Samples a closed Y/Z path in Bedrock units relative to the top-front pivot. */
    private static final class Tracks extends Moving {
        private static final int LINKS = 100;
        private static final double[][] KURGANETS = {
            {0, 0}, {0, 90}, {-1, 93}, {-3, 95}, {-6, 96}, {-9, 95}, {-16, 85}, {-18.2, 80},
            {-18.2, 11}, {-17, 8}, {-10, -3}, {-6, -5}, {-3, -4}, {-1, -2}, {0, 0}
        };
        private static final double[][] BORSUK = {
            {0, 0}, {0, 90}, {-1, 93}, {-3, 95}, {-6, 96}, {-9, 95}, {-15, 82}, {-17, 78},
            {-17, 14}, {-16, 10}, {-10, -3}, {-6, -5}, {-3, -4}, {-1, -2}, {0, 0}
        };
        private final double[][] path;
        private final double[] offsets;

        Tracks(EntityRendererProvider.Context context, double[][] path) {
            super(context);
            this.path = path;
            offsets = new double[path.length];
            // Arc length keeps links equally spaced through bends and long straight runs.
            for (int i = 1; i < path.length; i++) {
                offsets[i] = offsets[i - 1] + Math.hypot(
                        path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
            }
        }

        private enum Component { Y, Z, PITCH }

        private float sample(float phase, Component component) {
            double distance = phase * offsets[path.length - 1] / LINKS;
            int i = 0;
            while (i < path.length - 2 && offsets[i + 1] < distance) {
                i++;
            }
            double[] from = path[i];
            double[] to = path[i + 1];
            if (component == Component.PITCH) {
                return (float) Math.toDegrees(Math.atan2(to[0] - from[0], to[1] - from[1]));
            }
            int axis = component == Component.Y ? 0 : 1;
            double fraction = (distance - offsets[i]) / (offsets[i + 1] - offsets[i]);
            return (float) (from[axis] + (to[axis] - from[axis]) * fraction);
        }

        @Override
        public float getTrackDistance() {
            return 1f;
        }

        @Override
        public float getBoneMoveY(float phase) {
            return sample(phase, Component.Y);
        }

        @Override
        public float getBoneMoveZ(float phase) {
            return sample(phase, Component.Z);
        }

        @Override
        public float getBoneRotX(float phase) {
            return sample(phase, Component.PITCH);
        }

        @Override
        public boolean hideForTurretControllerWhileZooming() {
            return true;
        }
    }
}
