package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import net.minecraft.util.Mth;

final class Kf51Animation {
    private record Track(String action, String bone, boolean rotate, float[][] frames) {}
    private static final Track[] TRACKS = load();

    private static Track[] load() {
        try (var stream = Kf51Animation.class.getResourceAsStream("/assets/xvp/poses/kf51.json");
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, Track[].class);
        } catch (IOException error) {
            throw new UncheckedIOException(error);
        }
    }

    static void apply(Kf51 vehicle, VehicleModelInstance model, float partial, float open) {
        for (Track track : TRACKS) {
            var bone = VehicleMotion.visualPart(model, track.bone());
            if (bone == null) continue;
            float progress = switch (track.action()) {
                case "reload" -> vehicle.reloadProgress(partial);
                case "launcher_deploy" -> vehicle.launchProgress(partial);
                case "hatches_open" -> open;
                default -> throw new IllegalStateException(track.action());
            };
            float[][] frames = track.frames();
            float time = progress * frames[frames.length - 1][0];
            int index = 1;
            while (index < frames.length - 1 && frames[index][0] < time) index++;
            float[] start = frames[index - 1], end = frames[index];
            float phase = Mth.clamp((time - start[0]) / (end[0] - start[0]), 0, 1);
            if (track.rotate()) {
                bone.rotation.rotateX(Mth.lerp(phase, start[1], end[1]) * Mth.DEG_TO_RAD);
            } else {
                bone.x += Mth.lerp(phase, start[1], end[1]);
                bone.y += Mth.lerp(phase, start[2], end[2]);
                bone.z += Mth.lerp(phase, start[3], end[3]);
            }
        }
    }
}
