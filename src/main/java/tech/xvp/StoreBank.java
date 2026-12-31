// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.baked.BakedBedrockModel;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.baked.BakedBoneDefinition;

import java.util.Arrays;
import java.util.Map;
import java.util.WeakHashMap;

/** SBW fires ammo - 1. Bind original shot indices, including gaps in hand-authored LODs. */
enum StoreBank {
    ROCKET_12("rocket", 12, "Rocket"), ROCKET_38("rocket", 38, "Rocket"), ROCKET_40("rocket", 40, "Rocket"),
    ROUND_2("round", 2, "Missile"), ROUND_4("round", 4, "Missile"), ROUND_6("round", 6, "Missile"),
    ROUND_8("round", 8, "DriverMissile"), AT_6("at", 6, "DriverMissile"), AT_8("at", 8, "DriverMissile"),
    WOLF("wolf", 2, "RedWolf"), AIR("air", 2, "AirMissile"), RADAR("radar", 2, "RadarMissile"),
    JDAM("bomb", 4, "Bomb"), SDB2("sdb", 4, "SDB2");

    private record Mount(int shot, int bone) {}

    // Render thread only. Values contain no reference to a vehicle, model, or its mutable pose.
    private final Map<BakedBedrockModel, Mount[]> bindings = new WeakHashMap<>();
    private final String[] names;
    private final String weapon;

    StoreBank(String prefix, int capacity, String weapon) {
        names = new String[capacity];
        Arrays.setAll(names, i -> "move_" + prefix + i);
        this.weapon = weapon;
    }

    private Mount[] bind(BakedBedrockModel model) {
        Mount[] mounts = new Mount[names.length];
        int count = 0;
        for (int i = 0; i < names.length; i++) {
            int index = model.getIndex(names[i]);
            if (index < 0) continue;
            BakedBoneDefinition bone = model.bones()[index];
            if (bone.hasQuadsInTree() || bone.hasVerticesInTree()) mounts[count++] = new Mount(i, index);
        }
        return Arrays.copyOf(mounts, count);
    }

    void apply(VehicleModelInstance model, XvpVehicle vehicle) {
        var base = model.baseModel();
        Mount[] mounts = bindings.get(base);
        if (mounts == null) {
            mounts = bind(base);
            bindings.put(base, mounts);
        }
        if (mounts.length == 0) return;
        int ammo = vehicle.getAmmoCount(weapon);
        for (Mount mount : mounts) model.getBone(mount.bone).visible = mount.shot < ammo;
    }
}
