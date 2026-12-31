// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import net.minecraft.util.Mth;

/** Plays the authored Blockbench tracks against the vehicle's independent state clocks. */
final class ZbdAnimation {
    private record Track(String action, boolean rotate, float[][] frames) {}
    private record Channel(String part, String bone, Track track) {}
    private static final Channel[] TRACKS = load();

    private static Channel[] load() {
        try (var stream = ZbdAnimation.class.getResourceAsStream("/assets/xvp/poses/zbd_100.json");
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            Map<String, Track> tracks = new Gson().fromJson(reader, new TypeToken<Map<String, Track>>() {});
            return tracks.entrySet().stream()
                    .map(e -> new Channel(e.getKey(), "move_" + e.getKey(), e.getValue()))
                    .toArray(Channel[]::new);
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    static void apply(Zbd100 vehicle, VehicleModelInstance model, float partial, float open) {
        for (var entry : TRACKS) {
            String name = entry.part;
            var bone = VehicleMotion.visualPart(model, entry.bone);
            if (bone == null) continue;
            Track track = entry.track;
            float[][] frames = track.frames();
            float time = switch (track.action()) {
                case "crew_open", "ramp_open" -> open * frames[frames.length - 1][0];
                case "recoil" -> 2 * vehicle.fire.kick(XvpVehicle.MAIN_FIRE);
                case "coax" -> vehicle.fire.kick(XvpVehicle.COAX_FIRE);
                default -> vehicle.travel(track.action(), name, partial);
            };
            int i = 1;
            while (i < frames.length - 1 && frames[i][0] < time) i++;
            float[] a = frames[i - 1], b = frames[i];
            float t = Mth.clamp((time - a[0]) / (b[0] - a[0]), 0, 1);
            float x = Mth.lerp(t, a[1], b[1]);
            float y = Mth.lerp(t, a[2], b[2]);
            float z = Mth.lerp(t, a[3], b[3]);
            if (track.rotate()) {
                bone.rotation.rotateZYX(z * Mth.DEG_TO_RAD, y * Mth.DEG_TO_RAD, x * Mth.DEG_TO_RAD);
            } else {
                bone.x += x;
                bone.y += y;
                bone.z += switch (track.action()) {
                    case "recoil" -> z * 1.35f;
                    case "coax" -> z * 1.8f;
                    default -> z;
                };
            }
        }
    }
}
