package com.girlmod;

import com.mojang.brigadier.arguments.DoubleArgumentType;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityPose;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.SpawnReason;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import org.joml.Quaternionf;

import java.util.*;

/**
 * TISSU PHYSIQUE (côté serveur, fonctionne avec un Minecraft normal).
 * Jupes, robes, capes, rubans et cheveux sont des panneaux texturés (entités d'affichage "item_display") qui chevauchent le joueur.
 * Chaque panneau est un pendule amorti accroché à une charnière ; sa cible dépend de ta vitesse, de tes sauts/chutes, du vent
 * (WindManager) et d'un petit flottement. Mises à jour toutes les 2 ticks avec interpolation côté client.
 * Sécurité : toute erreur désactive le tissu pour le joueur concerné au lieu de planter le serveur.
 */
public final class ClothManager {
    private ClothManager() {}

    private static final String TAG = "girlmod_cloth";
    /** Ajustement vertical global (/tissus calibrer <dy>) si les panneaux semblent flotter trop haut ou trop bas. */
    public static double ATTACH_DY = 0.0;
    private static final Set<UUID> LIVE = new HashSet<>();
    private static final Map<UUID, Rig> RIGS = new HashMap<>();
    private static final Set<UUID> DISABLED = new HashSet<>();

    private static final class Strip {
        Entity e; String tex;
        boolean skirt, head; String kind;
        double alpha, ro, fo, hy, w, len, rest, k, c, bias; int idx;
        double theta, omega, phi, psi;
    }
    private static final class Rig {
        ServerWorld world; String sig; List<Strip> strips = new ArrayList<>();
        double lx, ly, lz;
    }

    // ------------------------------------------------------------------ construction des panneaux
    private static Strip strip(String kind, String tex, double ro, double fo, double hy, double w, double len, double rest, double k, double c, double bias, boolean head) {
        Strip s = new Strip();
        s.kind = kind; s.tex = tex; s.ro = ro; s.fo = fo; s.hy = hy; s.w = w; s.len = len; s.rest = rest; s.k = k; s.c = c; s.bias = bias; s.head = head;
        return s;
    }

    private static void addStrips(List<Strip> out, ClothesData.Cloth cfg) {
        switch (cfg.kind) {
            case "skirt" -> {
                for (int i = 0; i < 8; i++) {
                    Strip s = strip("skirt", cfg.tex, 0, 0, 0.70, 0.27, cfg.len, cfg.rest, cfg.k, cfg.c, 0, false);
                    s.skirt = true; s.alpha = 2 * Math.PI * i / 8; s.idx = i; out.add(s);
                }
            }
            case "cape" -> {
                double[] ro = {-0.19, 0, 0.19}, bias = {-0.10, 0, 0.10};
                for (int i = 0; i < 3; i++) { Strip s = strip("cape", cfg.tex, ro[i], -0.14, 1.38, 0.19, cfg.len, cfg.rest, cfg.k, cfg.c, bias[i], false); s.idx = i; out.add(s); }
            }
            case "ribbon" -> {
                for (int i = 0; i < 2; i++) { double sg = i == 0 ? 1 : -1;
                    Strip s = strip("ribbon", cfg.tex, sg * cfg.ro, cfg.fo, cfg.y, cfg.w, cfg.len, cfg.rest, cfg.k, cfg.c, sg * 0.35 + 0, true); s.idx = i; out.add(s); }
            }
            case "hair" -> addHair(out, cfg);
            default -> {}
        }
    }

    private static void addHair(List<Strip> out, ClothesData.Cloth cfg) {
        String st = cfg.style == null ? "long" : cfg.style;
        switch (st) {
            case "long" -> { double[] ro = {-0.20, -0.10, 0, 0.10, 0.20};
                for (int i = 0; i < 5; i++) out.add(hair(cfg, ro[i], -0.24, 1.72, 0.12, 0.95, 0.04, 0.18, 0.18, ro[i] * 0.4, i)); }
            case "bob" -> { double[] ro = {-0.17, -0.07, 0.07, 0.17};
                for (int i = 0; i < 4; i++) out.add(hair(cfg, ro[i], -0.24, 1.72, 0.11, 0.42, 0.04, 0.2, 0.2, ro[i] * 0.4, i)); }
            case "ponytail" -> { for (int i = 0; i < 2; i++) out.add(hair(cfg, i == 0 ? -0.05 : 0.05, -0.25, 1.78, 0.14, 0.90, 0.18, 0.12, 0.12, 0, i)); }
            case "twintails" -> { double[] ro = {-0.30, -0.30, 0.30, 0.30}, fo = {-0.05, -0.12, -0.05, -0.12};
                for (int i = 0; i < 4; i++) out.add(hair(cfg, ro[i], fo[i], 1.70, 0.13, 0.85, 0.12, 0.14, 0.14, ro[i] > 0 ? 0.25 : -0.25, i)); }
            case "braid" -> out.add(hair(cfg, 0, -0.24, 1.60, 0.14, 1.0, 0.04, 0.30, 0.30, 0, 0));
            default -> {}
        }
    }
    private static Strip hair(ClothesData.Cloth cfg, double ro, double fo, double hy, double w, double len, double rest, double k, double c, double bias, int idx) {
        Strip s = strip("hair", cfg.tex, ro, fo, hy, w, len, rest, k, c, bias, true); s.idx = idx; return s;
    }

    /** Panneaux voulus pour les vêtements actuellement portés (jambes, torse, tête). */
    private static List<Strip> wanted(ServerPlayerEntity p, StringBuilder sig) {
        List<Strip> out = new ArrayList<>();
        for (EquipmentSlot slot : new EquipmentSlot[]{EquipmentSlot.LEGS, EquipmentSlot.CHEST, EquipmentSlot.HEAD}) {
            ItemStack st = p.getEquippedStack(slot);
            if (st.isEmpty()) continue;
            Identifier id = Registries.ITEM.getId(st.getItem());
            ClothesData.Clothing cl = ModItems.BY_ITEM.get(id);
            String key = cl != null ? cl.asset : id.getPath().startsWith("hair_") ? id.getPath() : null;
            if (key == null) continue;
            ClothesData.Cloth cfg = ClothesData.CLOTH.get(key);
            if (cfg == null) continue;
            sig.append(key).append(';');
            addStrips(out, cfg);
        }
        return out;
    }

    // ------------------------------------------------------------------ entités
    private static void run(MinecraftServer server, String cmd) {
        server.getCommandManager().executeWithPrefix(server.getCommandSource().withSilent(), cmd);
    }

    private static void spawn(MinecraftServer server, ServerWorld w, ServerPlayerEntity p, Strip s) {
        Entity e = EntityType.ITEM_DISPLAY.create(w, SpawnReason.COMMAND);
        if (e == null) return;
        e.setPosition(p.getX(), p.getY(), p.getZ());
        e.addCommandTag(TAG);
        LIVE.add(e.getUuid());
        w.spawnEntity(e);
        e.startRiding(p, true);                  // le panneau suit le joueur côté client, sans retard
        s.e = e;
        run(server, "data merge entity " + e.getUuid() + " {item:{id:\"minecraft:paper\",count:1,components:{\"minecraft:item_model\":\"girlmod:" + s.tex
                + "\"}},item_display:\"none\",billboard:\"fixed\",view_range:0.6f,shadow_radius:0f,interpolation_duration:2}");
    }

    private static void despawn(UUID id) {
        Rig r = RIGS.remove(id);
        if (r == null) return;
        for (Strip s : r.strips) if (s.e != null) { LIVE.remove(s.e.getUuid()); s.e.discard(); }
    }

    // ------------------------------------------------------------------ boucle principale
    public static void init() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            long t = server.getTicks();
            if (t % 2 != 0) return;
            for (ServerWorld w : server.getWorlds()) {
                for (ServerPlayerEntity p : w.getPlayers()) {
                    try { tickPlayer(server, w, p, t); }
                    catch (Throwable ex) {
                        System.err.println("[girlmod] tissu désactivé pour " + p.getName().getString() + " : " + ex);
                        despawn(p.getUuid()); DISABLED.add(p.getUuid());
                    }
                }
            }
            for (UUID id : new ArrayList<>(RIGS.keySet())) if (server.getPlayerManager().getPlayer(id) == null) despawn(id);
        });

        // entités restées dans le monde après un arrêt brutal : on les supprime
        ServerEntityEvents.ENTITY_LOAD.register((entity, world) -> {
            if (entity.getType() == EntityType.ITEM_DISPLAY && entity.getCommandTags().contains(TAG) && !LIVE.contains(entity.getUuid())) entity.discard();
        });
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> { for (UUID id : new ArrayList<>(RIGS.keySet())) despawn(id); });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
            dispatcher.register(CommandManager.literal("tissus")
                .then(CommandManager.literal("off").executes(ctx -> {
                    ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                    p.setAttached(ModAttachments.NO_CLOTH, true); despawn(p.getUuid());
                    RomanceManager.info(p, "Tissus animés désactivés (les vêtements restent portés normalement).");
                    return 1;
                }))
                .then(CommandManager.literal("on").executes(ctx -> {
                    ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                    p.setAttached(ModAttachments.NO_CLOTH, false); DISABLED.remove(p.getUuid());
                    RomanceManager.info(p, "Tissus animés activés.");
                    return 1;
                }))
                .then(CommandManager.literal("calibrer").then(CommandManager.argument("dy", DoubleArgumentType.doubleArg(-2.0, 2.0)).executes(ctx -> {
                    ATTACH_DY = DoubleArgumentType.getDouble(ctx, "dy");
                    ctx.getSource().sendFeedback(() -> Text.literal("Décalage vertical des tissus : " + ATTACH_DY + " (si les panneaux flottent trop haut, mets une valeur négative)."), false);
                    return 1;
                })))));
    }

    private static void tickPlayer(MinecraftServer server, ServerWorld w, ServerPlayerEntity p, long t) {
        UUID id = p.getUuid();
        if (DISABLED.contains(id) || p.getAttachedOrElse(ModAttachments.NO_CLOTH, false) || p.isSpectator() || !p.isAlive()) { despawn(id); return; }
        StringBuilder sig = new StringBuilder();
        List<Strip> want = wanted(p, sig);
        Rig rig = RIGS.get(id);
        if (rig != null) {
            boolean broken = false;
            for (Strip s : rig.strips) if (s.e == null || s.e.isRemoved()) { broken = true; break; }
            if (rig.world != w || !rig.sig.equals(sig.toString()) || broken) { despawn(id); rig = null; }
        }
        if (want.isEmpty()) return;
        if (rig == null) {
            rig = new Rig(); rig.world = w; rig.sig = sig.toString(); rig.strips = want;
            rig.lx = p.getX(); rig.ly = p.getY(); rig.lz = p.getZ();
            for (Strip s : want) spawn(server, w, p, s);
            RIGS.put(id, rig);
        }

        double dt = 2.0;
        double vx = (p.getX() - rig.lx) / dt, vy = (p.getY() - rig.ly) / dt, vz = (p.getZ() - rig.lz) / dt;
        rig.lx = p.getX(); rig.ly = p.getY(); rig.lz = p.getZ();
        EntityPose pose = p.getPose();
        boolean hidden = p.isInvisible() || (pose != EntityPose.STANDING && pose != EntityPose.CROUCHING);
        double sc = p.getScale(), H = p.getHeight();
        double ang = WindManager.angle(t), sw = WindManager.strength(w, t);
        if (!w.isSkyVisible(p.getBlockPos())) sw *= 0.3;
        double wx = Math.cos(ang), wz = Math.sin(ang);
        double yawB = Math.toRadians(p.getBodyYaw()), yawH = Math.toRadians(p.getHeadYaw());

        for (Strip s : rig.strips) {
            double yaw = s.head ? yawH : yawB;
            double fx = -Math.sin(yaw), fz = Math.cos(yaw), rx = -Math.cos(yaw), rz = -Math.sin(yaw);
            double nx, nz, hx, hz;
            if (s.skirt) {
                double ca = Math.cos(s.alpha), sa = Math.sin(s.alpha);
                nx = ca * fx + sa * rx; nz = ca * fz + sa * rz; hx = 0.30 * sc * nx; hz = 0.30 * sc * nz;
            } else {
                nx = -fx; nz = -fz; hx = (s.fo * fx + s.ro * rx) * sc; hz = (s.fo * fz + s.ro * rz) * sc;
            }
            double vo = vx * nx + vz * nz, vlat = vx * rx + vz * rz, wo = wx * nx + wz * nz;
            double drag = s.skirt ? 3.4 : s.kind.equals("cape") ? 4.5 : s.kind.equals("ribbon") ? 4.0 : 3.2;
            double windK = s.skirt ? 0.40 : 0.50;
            double flutter = 0.05 * (0.5 + sw) * Math.sin(0.35 * t + 1.7 * s.idx + (s.skirt ? 0 : 2.0));
            double target = s.rest + 0.10 * sw + windK * sw * wo - drag * vo - 1.6 * vy + flutter;
            double phiTarget = s.skirt ? 0 : -1.6 * vlat + 0.25 * sw * (wx * rx + wz * rz) + 0.5 * flutter;
            for (int it = 0; it < 2; it++) {
                s.omega += -s.k * (s.theta - target) - s.c * s.omega;
                s.theta += s.omega;
                s.psi += -0.25 * (s.phi - phiTarget) - 0.18 * s.psi;
                s.phi += s.psi;
            }
            s.theta = Math.max(0.04, Math.min(1.35, s.theta));
            s.phi = Math.max(-0.9, Math.min(0.9, s.phi));

            double beta = Math.atan2(nx, nz) + s.phi + s.bias;
            Quaternionf q = new Quaternionf().rotationY((float) beta).rotateX((float) (-s.theta));
            double width = s.w * sc * (s.skirt ? 1.0 + 0.5 * s.len * Math.sin(s.theta) / 0.30 : 1.0);
            double length = s.len * sc;
            double hy = s.hy * sc - H + ATTACH_DY;
            if (pose == EntityPose.CROUCHING) hy -= 0.12 * sc;
            if (hidden) { width = 0; length = 0; }
            run(server, String.format(Locale.ROOT,
                    "data merge entity %s {transformation:{translation:[%.4ff,%.4ff,%.4ff],left_rotation:[%.5ff,%.5ff,%.5ff,%.5ff],scale:[%.4ff,%.4ff,1.0f],right_rotation:[0.0f,0.0f,0.0f,1.0f]},start_interpolation:0,interpolation_duration:2}",
                    s.e.getUuid(), hx, hy, hz, q.x, q.y, q.z, q.w, width, length));
        }
    }
}
