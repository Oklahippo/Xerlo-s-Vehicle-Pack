package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.ModRenderTypes;
import com.atsuishio.superbwarfare.client.renderer.entity.GeoVehicleRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import java.util.List;
import java.util.Map;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.registries.BuiltInRegistries;

import static tech.xvp.XvpVehicle.COAX_FIRE;
import static tech.xvp.XvpVehicle.MAIN_FIRE;
import static tech.xvp.XvpVehicle.RIGHT_FIRE;
import static tech.xvp.XvpVehicle.STATION_FIRE;

final class MuzzleFlash {
    private record Mount(byte channel, String bone, double lateral, double height, double depth, float size) {}

    private static final Mount CHIN = new Mount(MAIN_FIRE, "move_feed_main", 0, 9.68, -90.46, 1.8f);
    private static final Mount BELLY = new Mount(STATION_FIRE, "move_idws_spin", 4.25, 6, -4.5, 1.25f);
    private static final Map<String, List<Mount>> MOUNTS = Map.ofEntries(
            Map.entry("kf51", List.of(
                    new Mount(MAIN_FIRE, "move_feed_main", 0, 31.23, -117.22, 5.6f),
                    new Mount(COAX_FIRE, "move_feed_coax", -4.16, 35.73, -50.4, .95f),
                    new Mount(STATION_FIRE, "move_feed_station", 4.96, 46.72, 37.12, 1.2f))),
            Map.entry("m1e3", List.of(
                    new Mount(MAIN_FIRE, "move_gun_recoil", 0, 31.52, -91.34, 5.2f),
                    new Mount(COAX_FIRE, "move_feed_coax", -3.62, 33.18, -40.09, .95f),
                    new Mount(STATION_FIRE, "move_rws_slide", 14.75, 46.32, -17.25, 1.55f))),
            Map.entry("object_787", List.of(
                    new Mount(MAIN_FIRE, "move_recoil_L", 20.384, 31.39, -21.51, 2.15f),
                    new Mount(RIGHT_FIRE, "move_recoil_R", -20.384, 31.39, -21.51, 2.15f),
                    new Mount(STATION_FIRE, "move_feed_station", -6.61, 44.26, -22.57, 1.2f))),
            Map.entry("zbd_100", List.of(
                    new Mount(MAIN_FIRE, "move_cannon_40", 0, 37.46, -40, 2.6f),
                    new Mount(COAX_FIRE, "move_coax", -5.89, 39.66, -7.66, .95f))),
            Map.entry("borsuk", List.of(
                    new Mount(MAIN_FIRE, "move_feed_main", -.84, 41.92, -39.52, 2.15f),
                    new Mount(COAX_FIRE, "move_feed_coax", -4.3, 41.9, -12.6, .95f))),
            Map.entry("kurganets_25", List.of(
                    new Mount(MAIN_FIRE, "move_feed_main", 0, 40.77, -22.35, 2.15f),
                    new Mount(COAX_FIRE, "move_feed_coax", 4.32, 40.77, 10.04, .95f))),
            Map.entry("mi_35m", List.of(
                    new Mount(MAIN_FIRE, "move_feed_main", -1.35, 10.14, -105.35, 1.45f),
                    new Mount(MAIN_FIRE, "move_feed_main", 1.35, 10.14, -105.35, 1.45f))),
            Map.entry("f_35b", List.of(new Mount(MAIN_FIRE, "move_feed_main", 0, 15.85, -.72, 1.85f))),
            Map.entry("rah_66", List.of(CHIN)),
            Map.entry("comanche_beast", List.of(CHIN)),
            Map.entry("mv_75a", List.of(new Mount(MAIN_FIRE, "move_cluster", 0, 7.33, -129.15, 1.8f))),
            Map.entry("v_22", List.of(BELLY)),
            Map.entry("osprey_hawk", List.of(BELLY, new Mount(MAIN_FIRE, "move_cluster", 0, 15.34, -133.3, 1.8f))));

    static void draw(XvpVehicle vehicle, VehicleModelInstance model, PoseStack stack, MultiBufferSource buffer) {
        var mounts = MOUNTS.get(BuiltInRegistries.ENTITY_TYPE.getKey(vehicle.getType()).getPath());
        if (mounts == null) return;
        for (var mount : mounts) {
            float age = vehicle.fire.age(mount.channel);
            float life = mount.size > 4 ? 1.6f : .72f;
            if (age < 0 || age >= life) continue;
            var parent = model.getBone(mount.bone);
            if (parent == null || !parent.visible) continue;
            var flare = GeoVehicleRenderer.Companion.getFlareModelInstance();
            if (flare == null) return;
            var texture = GeoVehicleRenderer.Companion.getMUZZLE_FLARE();
            float fade = 1 - age / life;
            float scale = mount.size * (.56f + .44f * fade);
            stack.pushPose();
            stack.last().pose().mul(parent.getGlobalTransform(model));
            stack.translate(-mount.lateral / 16, mount.height / 16, mount.depth / 16);
            stack.scale(scale, scale, scale);
            flare.renderToBuffer(stack, buffer, RenderType.entityTranslucentEmissive(texture),
                    ModRenderTypes.POLY_MESH_TRANSLUCENT_EMISSIVE.apply(texture),
                    LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, 1, 1, 1, fade);
            stack.popPose();
        }
    }
}
