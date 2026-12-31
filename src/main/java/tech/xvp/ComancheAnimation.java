// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import net.minecraft.util.Mth;

/** Interpolate independent Blockbench channels, including the sliding gear braces. */
final class ComancheAnimation {
    private record Track(String action, String bone, boolean rotate, float[][] frames) {}
    private static final Track[] TRACKS = load();

    private static Track[] load() {
        try (var stream = ComancheAnimation.class.getResourceAsStream("/assets/xvp/poses/rah_66.json");
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, Track[].class);
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    static void apply(Comanche vehicle, VehicleModelInstance model, float partial, float open) {
        for (Track track : TRACKS) {
            var bone = VehicleMotion.visualPart(model, track.bone());
            if (bone == null) continue;
            float[][] frames = track.frames();
            float time = switch (track.action()) {
                case "gear_open" -> vehicle.gear(partial);
                case "bay_open" -> vehicle.bay(partial);
                case "cannon_deploy" -> vehicle.gun(partial);
                case "canopy_open" -> open * frames[frames.length - 1][0];
                default -> throw new IllegalStateException(track.action());
            };
            int i = 1;
            while (i < frames.length - 1 && frames[i][0] < time) i++;
            float[] a = frames[i - 1], b = frames[i];
            float t = Mth.clamp((time - a[0]) / (b[0] - a[0]), 0, 1);
            float x = Mth.lerp(t, a[1], b[1]);
            float y = Mth.lerp(t, a[2], b[2]);
            float z = Mth.lerp(t, a[3], b[3]);
            if (!track.rotate()) {
                bone.x += x;
                bone.y += y;
                bone.z += z;
            } else if (track.bone().equals("turret") || track.bone().equals("barrel")) {
                float aim = Mth.clamp((time - 39) / 9, 0, 1);
                bone.rotation.slerp(new org.joml.Quaternionf().rotationZYX(z * Mth.DEG_TO_RAD,
                        y * Mth.DEG_TO_RAD, x * Mth.DEG_TO_RAD), 1 - aim);
            } else {
                bone.rotation.rotateZYX(z * Mth.DEG_TO_RAD, y * Mth.DEG_TO_RAD, x * Mth.DEG_TO_RAD);
            }
        }
    }
}
