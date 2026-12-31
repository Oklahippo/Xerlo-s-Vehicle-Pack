// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.init.ModItems;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.fml.common.Mod.EventBusSubscriber;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.api.distmarker.Dist;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** Loaded only by tools/run_regression.py in its own client and new integrated world. */
@EventBusSubscriber(modid = "xvp", value = Dist.CLIENT)
public final class RegressionClient {
    private static int menu, ticks;
    private static volatile boolean finished;
    private static volatile Throwable failure;
    private static java.util.concurrent.CompletableFuture<Void> reload;
    private static boolean restoring;
    private static final String PACK = "file/xvp-qa-override";

    private static void require(boolean condition, String label) {
        if (!condition) throw new AssertionError(label);
    }

    private static List<EntityType<VehicleEntity>> fleet() {
        return List.of(XvpMod.KURGANETS.get(), XvpMod.ZBD_100.get(), XvpMod.OBJECT_787.get(),
                XvpMod.F35B.get(), XvpMod.HAWK.get(), XvpMod.KF51.get(), XvpMod.M1E3.get(),
                XvpMod.LY1.get(), XvpMod.RAH_66.get(), XvpMod.COMANCHE_BEAST.get(), XvpMod.MV75.get(),
                XvpMod.MI_35M.get(), XvpMod.BORSUK.get(), XvpMod.V22.get());
    }

    private static boolean hidden(EntityType<?> type) {
        return type == XvpMod.COMANCHE_BEAST.get() || type == XvpMod.MV75.get() || type == XvpMod.M1E3.get();
    }

    private static void serverTests(ServerLevel level, ServerPlayer player) {
        BlockPos pad = new BlockPos(player.getBlockX(), 270, player.getBlockZ());
        for (var pos : BlockPos.betweenClosed(pad.offset(-8, 0, -8), pad.offset(8, 0, 24))) {
            level.setBlock(pos, Blocks.STONE.defaultBlockState(), 2);
        }
        for (var type : fleet()) {
            var sample = type.create(level);
            var copy = type.create(level);
            sample.setHealth(sample.getHealth() * .7f);
            copy.load(sample.saveWithoutId(new CompoundTag()));
            require(Math.abs(copy.getHealth() - sample.getHealth()) < .01, "NBT health " + type);
            require(copy.getMaxPassengers() == sample.getMaxPassengers(), "NBT seats " + type);
            require(sample.getPickResult().isEmpty() == hidden(type), "server pick " + type);
            if (hidden(type) || type == XvpMod.V22.get()) {
                sample.moveTo(pad.getX(), 271, pad.getZ(), 0, 0);
                level.addFreshEntity(sample);
                player.setShiftKeyDown(true);
                var result = sample.onCrowbarInteract(new ItemStack(ModItems.CROWBAR.get()), player, InteractionHand.MAIN_HAND);
                player.setShiftKeyDown(false);
                require(hidden(type) ? result == InteractionResult.FAIL && !sample.isRemoved()
                        : result.consumesAction() && sample.isRemoved(), "crowbar " + type + " " + result);
                sample.discard();
            }
        }
        System.out.println("XVP-QA NBT 14 damaged vehicles, server picks 14, crowbar 4 including M1E3");
        for (var type : List.of(XvpMod.V22.get(), XvpMod.HAWK.get())) {
            var osprey = (Osprey) type.create(level);
            osprey.moveTo(pad.getX(), 271, pad.getZ(), 0, 0);
            level.addFreshEntity(osprey);
            for (int seat : new int[]{0, 2, 17}) {
                Vec3 aisle = osprey.cabin.dismount(player, seat);
                require(aisle != null, "no cabin position " + type + " seat " + seat);
                player.teleportTo(aisle.x, aisle.y, aisle.z);
                require(osprey.cabin.inside(player), "outside aisle " + seat);
            }
            osprey.discard();
        }
        System.out.println("XVP-QA Osprey aisle positions 6");
        var jet = (F35B) XvpMod.F35B.get().create(level);
        var tank = XvpMod.M1E3.get().create(level);
        jet.moveTo(pad.getX(), 291, pad.getZ(), 0, 0);
        tank.moveTo(pad.getX(), 271, pad.getZ() + 18, 0, 0);
        level.addFreshEntity(jet);
        level.addFreshEntity(tank);
        var cow = EntityType.COW.create(level);
        require(GuidedBomb.groundVehicle(tank), "SDB2 single-block bridge");
        tank.setPos(tank.getX(), 278, tank.getZ());
        require(!GuidedBomb.groundVehicle(tank), "SDB2 elevated target");
        tank.setPos(tank.getX(), 271, tank.getZ());
        level.setBlock(pad.offset(0, -1, 18), Blocks.STONE.defaultBlockState(), 2);
        require(GuidedBomb.groundVehicle(tank), "SDB2 solid ground");
        require(!GuidedBomb.groundVehicle(jet) && !GuidedBomb.groundVehicle(player)
                && !GuidedBomb.groundVehicle(cow), "SDB2 negative filters");
        player.startRiding(jet, true);
        jet.changeSeat(player, 0);
        var point = new Vec3(pad.getX() + .5, 271, pad.getZ() + 12.5);
        var coordinate = new Guidance.Aim(jet.getId(), 0, point);
        var vehicle = new Guidance.Aim(jet.getId(), tank.getId(), tank.position());
        for (int slot : new int[]{3, 4}) {
            boolean small = slot == 4;
            jet.setWeaponIndex(0, slot);
            require((small ? "SDB2" : "Bomb").equals(jet.getGunName(0)), "station " + slot);
            require(jet.releaseTarget(player, small) == null, "unguided release " + slot);
            jet.designate(player, coordinate);
            var mark = jet.releaseTarget(player, small);
            require(mark != null && mark.vehicle() == null && mark.point().distanceTo(point) < .01, "point " + slot);
            jet.designate(player, vehicle);
            mark = jet.releaseTarget(player, small);
            require(small ? mark != null && tank.getUUID().equals(mark.vehicle()) : mark == null, "vehicle " + slot);
        }
        player.stopRiding();
        jet.discard();
        tank.discard();
        System.out.println("XVP-QA JDAM/SDB2 stations, designation and filters");
    }

    private static void materials(Minecraft client, boolean override) {
        RenderType[] captured = new RenderType[1];
        MultiBufferSource sink = type -> { captured[0] = type; return null; };
        for (var material : HullMaterial.values()) {
            var type = switch (material) {
                case KF51 -> XvpMod.KF51.get();
                case M1E3 -> XvpMod.M1E3.get();
                case OBJECT_787 -> XvpMod.OBJECT_787.get();
                case KURGANETS -> XvpMod.KURGANETS.get();
            };
            var tank = type.create(client.level);
            ResourceLocation texture = tank.getModelEntries().get(0).getTexture();
            var original = RenderType.entityTranslucent(texture);
            var wrapped = material.forVehicle(tank, sink);
            if (override && material == HullMaterial.M1E3) {
                require(wrapped == sink, "pack override must preserve translucency");
                continue;
            }
            wrapped.getBuffer(original);
            require(captured[0] == RenderType.entityCutoutNoCull(texture), "stock material " + type);
            var skin = RenderType.entityTranslucent(texture.withSuffix(".skin"));
            wrapped.getBuffer(skin);
            require(captured[0] == skin, "skin " + type);
            boolean oldThermal = ClientEventHandler.activeThermalImaging;
            try {
                ClientEventHandler.activeThermalImaging = true;
                require(material.forVehicle(tank, sink) == sink, "thermal " + type);
            } finally {
                ClientEventHandler.activeThermalImaging = oldThermal;
            }
            tank.setWreck(true);
            require(material.forVehicle(tank, sink) == sink, "wreck " + type);
        }
        System.out.println("XVP-QA materials, skins, thermal and wreck fallbacks, custom pack=" + override);
    }

    private static void clientTests(Minecraft client) {
        int levels = 0, empty = 0;
        for (var type : fleet()) {
            var sample = type.create(client.level);
            require(sample.getPickResult().isEmpty() == hidden(type), "client pick " + type);
            var camera = client.gameRenderer.getMainCamera().getPosition();
            var renderer = (BasicVehicleRenderer) client.getEntityRenderDispatcher().getRenderer(sample);
            for (int distance : new int[]{0, 16, 24, 32, 64}) {
                sample.setPos(camera.x + distance + 1, camera.y, camera.z);
                var entry = renderer.getCurrentModelEntry(new PoseStack(), sample);
                require(entry != null && (distance == 0 ? !entry.isLOD() : entry.getLodDistance() == distance),
                        "LOD " + type + " " + distance);
                var model = entry.getInstance();
                for (var part : model.baseModel().bones()) {
                    if (part.name().startsWith("move_") && !part.hasQuadsInTree() && !part.hasVerticesInTree()) empty++;
                }
                levels++;
            }
        }
        System.out.println("XVP-QA client picks 14, camera levels " + levels + ", empty baked subtrees " + empty);
        materials(client, false);
        for (var type : List.of(XvpMod.MI_35M.get(), XvpMod.HAWK.get(), XvpMod.COMANCHE_BEAST.get())) {
            var one = (XvpVehicle) type.create(client.level);
            var two = (XvpVehicle) type.create(client.level);
            var bank = type == XvpMod.MI_35M.get() ? StoreBank.ROCKET_40 : StoreBank.ROCKET_38;
            for (int ammo : new int[]{17, 0, 33}) {
                var current = ammo == 0 ? two : one;
                current.modifyGunData("Rocket", data -> { data.ammo.set(ammo); data.nbtVersion.invalidateState(); });
                require(current.getAmmoCount("Rocket") == ammo, "rocket magazine " + type);
                for (var entry : current.getModelEntries()) {
                    var model = entry.getInstance();
                    model.resetPose();
                    bank.apply(model, current);
                    for (var bone : model.baseModel().bones()) {
                        if (!bone.name().matches("move_rocket[0-9]+") ||
                                !bone.hasQuadsInTree() && !bone.hasVerticesInTree()) continue;
                        int index = Integer.parseInt(bone.name().substring("move_rocket".length()));
                        require(model.getBone(bone.index()).visible == (index < ammo), type + " " + bone.name());
                    }
                }
            }
        }
        System.out.println("XVP-QA alternating rocket magazines across 3 airframes and all levels");
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var client = Minecraft.getInstance();
        if (client.screen instanceof TitleScreen && client.getOverlay() == null && ++menu == 15) {
            require(Files.isRegularFile(Path.of("xvp-qa-only")), "must run in an isolated project");
            client.options.pauseOnLostFocus = false;
            client.createWorldOpenFlows().createFreshLevel("XvpRegression-" + System.currentTimeMillis(),
                    new LevelSettings("XvpRegression", GameType.CREATIVE, false, Difficulty.PEACEFUL, true,
                            new GameRules(), WorldDataConfiguration.DEFAULT),
                    new WorldOptions(42L, false, false), WorldPresets::createNormalWorldDimensions);
        }
        var server = client.getSingleplayerServer();
        if (server == null || client.player == null || client.level == null) return;
        if (++ticks == 45) {
            server.execute(() -> {
                try {
                    serverTests(server.overworld(), server.getPlayerList().getPlayers().get(0));
                } catch (Throwable error) {
                    failure = error;
                } finally {
                    finished = true;
                }
            });
        }
        if (finished && ticks >= 60) {
            if (failure != null) throw new AssertionError("XVP-QA server failed", failure);
            clientTests(client);
            finished = false;
            client.getResourcePackRepository().reload();
            require(client.getResourcePackRepository().addPack(PACK), "enable temporary pack");
            reload = client.reloadResourcePacks();
        } else if (reload != null && reload.isDone()) {
            reload.join();
            materials(client, !restoring);
            if (!restoring) {
                require(client.getResourcePackRepository().removePack(PACK), "disable temporary pack");
                restoring = true;
                reload = client.reloadResourcePacks();
                return;
            }
            reload = null;
            System.out.println("XVP-QA PASS");
            client.stop();
        }
    }
}
