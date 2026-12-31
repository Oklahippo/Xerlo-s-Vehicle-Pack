package tech.xvp;

import net.minecraft.util.Mth;

final class FireMotion {
    private final int[] pending = {-100, -100, -100, -100};
    private final double[] start = {-100, -100, -100, -100};
    private final float[] residual = new float[4];
    private final float[] age = {100, 100, 100, 100};
    private final float[] length = new float[4];
    private final float[] lead = new float[4];
    private final int[] spacing = new int[4];
    private double lastSample = -100;
    private int newestBarrel;
    private final float[] kick = new float[4];

    void trigger(byte channel, int tick, int previous) {
        int index = channel - XvpVehicle.MAIN_FIRE;
        pending[index] = tick;
        spacing[index] = tick - previous;
        if (channel == XvpVehicle.MAIN_FIRE || channel == XvpVehicle.RIGHT_FIRE) newestBarrel = index;
    }

    void sample(XvpVehicle vehicle, float partial) {
        double now = vehicle.tickCount + (double) partial;
        float halfFrame = Mth.clamp((float) (now - lastSample) * .5f, 0, .33f);
        lastSample = now;
        for (int index = 0; index < start.length; index++) {
            if (pending[index] >= 0 && vehicle.tickCount - pending[index] > 2) pending[index] = -1;
            if (pending[index] >= 0 && !(vehicle instanceof Object787 && waitForOtherBarrel(index, now))) {
                float elapsed = (float) (now - start[index]) + lead[index] - halfFrame;
                residual[index] = displacement(elapsed, length[index], residual[index]);
                float period = Math.max(1.12f, spacing[index] * 1.05f);
                length[index] = Math.min(duration(vehicle, index), period);
                lead[index] = halfFrame;
                start[index] = now;
                pending[index] = -1;
            }
            age[index] = (float) (now - start[index]);
            kick[index] = displacement(age[index] + lead[index], length[index], residual[index]);
        }
    }

    private boolean waitForOtherBarrel(int index, double now) {
        int right = XvpVehicle.RIGHT_FIRE - XvpVehicle.MAIN_FIRE;
        if (index != 0 && index != right) return false;
        int other = right - index;
        return now - start[other] < .85 || (pending[other] >= 0 && newestBarrel == index);
    }

    private static float displacement(float elapsed, float duration, float from) {
        if (elapsed < 0 || elapsed >= duration) return 0;
        float peak = Math.min(duration * .31f, 1.3f);
        if (elapsed < peak) {
            float fraction = elapsed / peak;
            return Mth.lerp(fraction * (2 - fraction), from, 1);
        }
        float fraction = (elapsed - peak) / (duration - peak);
        return 1 - fraction * fraction * (3 - 2 * fraction);
    }

    private static float duration(XvpVehicle vehicle, int index) {
        if (index == 1) return 2;
        if (index == 2) return vehicle instanceof M1E3 ? 3.3f : 2.6f;
        if (vehicle instanceof Kf51) return 13;
        if (vehicle instanceof Object787 || vehicle.getType() == XvpMod.BORSUK.get()) return 3.8f;
        if (vehicle instanceof Zbd100) return 4.8f;
        if (vehicle.getType() == XvpMod.MI_35M.get()) return 1.35f;
        return 2;
    }

    float age(byte channel) {
        return age[channel - XvpVehicle.MAIN_FIRE];
    }

    float kick(byte channel) {
        return kick[channel - XvpVehicle.MAIN_FIRE];
    }
}
