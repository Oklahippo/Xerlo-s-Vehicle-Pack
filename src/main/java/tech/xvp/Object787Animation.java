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

final class Object787Animation {
    private record Track(String action, boolean rotate, float[][] frames) {}
    private static final Map<String, Track> TRACKS = load();

    private static Map<String, Track> load() {
        try (var stream = Object787Animation.class.getResourceAsStream("/assets/xvp/poses/object_787.json");
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, new TypeToken<Map<String, Track>>() {});
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    static void apply(Object787 vehicle, VehicleModelInstance model, float partial, float open) {
        for (var entry : TRACKS.entrySet()) {
            String name = entry.getKey();
            var bone = model.getBone(name);
            if (bone == null) continue;
            Track track = entry.getValue();
            float[][] frames = track.frames();
            float time = switch (track.action()) {
                case "hatches" -> (name.equals("move_hatch_R") ? Math.max(open, vehicle.commanderHatch(partial)) : open)
                        * frames[frames.length - 1][0];
                case "mg_pitch" -> -Mth.lerp(partial, vehicle.getGunXRotO(), vehicle.getGunXRot());
                default -> .4f * vehicle.fire.kick(track.action().equals("fire_L")
                        ? XvpVehicle.MAIN_FIRE : XvpVehicle.RIGHT_FIRE);
            };
            int index = 1;
            while (index < frames.length - 1 && frames[index][0] < time) index++;
            float[] start = frames[index - 1], end = frames[index];
            float phase = Mth.clamp((time - start[0]) / (end[0] - start[0]), 0, 1);
            float offsetX = Mth.lerp(phase, start[1], end[1]);
            float offsetY = Mth.lerp(phase, start[2], end[2]);
            float offsetZ = Mth.lerp(phase, start[3], end[3]);
            if (track.rotate()) {
                bone.rotation.rotateZYX(offsetZ * Mth.DEG_TO_RAD, offsetY * Mth.DEG_TO_RAD, offsetX * Mth.DEG_TO_RAD);
            } else {
                bone.x += offsetX;
                bone.y += offsetY;
                boolean cannon = track.action().equals("fire_L") || track.action().equals("fire_R");
                bone.z += cannon ? offsetZ * 1.45f : offsetZ;
            }
        }
    }
}
