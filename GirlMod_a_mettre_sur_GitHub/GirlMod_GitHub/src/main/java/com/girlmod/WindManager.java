package com.girlmod;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.item.ItemStack;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.Vec3d;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

/**
 * Vent : une direction qui tourne lentement, des rafales, plus fort sous la pluie.
 * Les vêtements "flottants" (jupes, robes, rubans, capes, ailes) laissent des particules de tissu
 * qui partent dans le sens du vent, et derrière toi quand tu cours. (Pas de vraie simulation de tissu :
 * ça demanderait du code de rendu côté client.)
 */
public final class WindManager {
    private WindManager() {}
    private static final Random RNG = new Random();
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
    private static final Map<UUID, Vec3d> LAST = new HashMap<>();

    /** Angle du vent en radians (0 = vers l'est, π/2 = vers le sud). */
    public static double angle(long t) { return Math.sin(t / 2400.0) * Math.PI + 0.6 * Math.sin(t / 700.0); }
    public static double strength(ServerWorld w, long t) {
        double base = 0.35 + 0.35 * (0.5 + 0.5 * Math.sin(t / 260.0)) + 0.15 * Math.sin(t / 53.0);
        if (w.isRaining()) base += 0.25;
        if (w.isThundering()) base += 0.2;
        return Math.max(0.1, Math.min(1.0, base));
    }

    private static ParticleEffect particleFor(String style) {
        return switch (style) {
            case "kawaii", "sakura" -> ParticleTypes.CHERRY_LEAVES;
            case "fairy", "elegant", "royal", "glamour" -> ParticleTypes.END_ROD;
            case "mage" -> ParticleTypes.ENCHANT;
            case "punk", "rock" -> ParticleTypes.ELECTRIC_SPARK;
            case "volcanic" -> ParticleTypes.SMALL_FLAME;
            case "aquatic" -> ParticleTypes.BUBBLE;
            case "gothic" -> ParticleTypes.SMOKE;
            case "cottage", "summer" -> ParticleTypes.HAPPY_VILLAGER;
            default -> ParticleTypes.WHITE_ASH;
        };
    }

    public static void init() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            long t = server.getTicks();
            if (t % 4 != 0) return;
            for (ServerWorld w : server.getWorlds()) {
                double ang = angle(t), str = strength(w, t);
                double wx = Math.cos(ang), wz = Math.sin(ang);
                for (ServerPlayerEntity p : w.getPlayers()) {
                    if (p.isSpectator()) continue;
                    int flow = 0; String style = null;
                    for (EquipmentSlot slot : SLOTS) {
                        ItemStack st = p.getEquippedStack(slot);
                        if (st.isEmpty()) continue;
                        ClothesData.Clothing c = ModItems.BY_ITEM.get(Registries.ITEM.getId(st.getItem()));
                        if (c != null && c.flow > flow) { flow = c.flow; style = c.style; }
                    }
                    Vec3d now = new Vec3d(p.getX(), p.getY(), p.getZ());
                    Vec3d prev = LAST.put(p.getUuid(), now);
                    double mx = prev == null ? 0 : (now.x - prev.x) / 4.0, mz = prev == null ? 0 : (now.z - prev.z) / 4.0;
                    double speed = Math.sqrt(mx * mx + mz * mz);
                    if (flow == 0 || style == null) continue;
                    boolean outside = w.isSkyVisible(p.getBlockPos());
                    double k = (outside ? str : str * 0.25) + Math.min(1.0, speed * 4.0);   // dehors ou en courant : plus de mouvement
                    if (RNG.nextDouble() > 0.25 * flow * (0.4 + k)) continue;
                    ParticleEffect fx = particleFor(style);
                    double yaw = Math.toRadians(p.getYaw());
                    double bx = Math.sin(yaw), bz = -Math.cos(yaw);                       // derrière le joueur
                    double dx = wx * 0.06 * (0.5 + str) - mx * 0.9 + bx * 0.02 * speed * 10;
                    double dz = wz * 0.06 * (0.5 + str) - mz * 0.9 + bz * 0.02 * speed * 10;
                    // jupe / robe : au niveau des hanches ; ruban, cape : plus haut et dans le dos
                    double hy = flow >= 2 && RNG.nextBoolean() ? 1.25 : 0.6 + RNG.nextDouble() * 0.2;
                    double ox = (RNG.nextDouble() - 0.5) * 0.5 + (hy > 1.0 ? bx * 0.35 : 0);
                    double oz = (RNG.nextDouble() - 0.5) * 0.5 + (hy > 1.0 ? bz * 0.35 : 0);
                    w.spawnParticles(fx, p.getX() + ox, p.getY() + hy, p.getZ() + oz, 0, dx, 0.02 + RNG.nextDouble() * 0.03, dz, 1.0);
                }
            }
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
            dispatcher.register(CommandManager.literal("vent").executes(ctx -> {
                ServerWorld w = ctx.getSource().getWorld();
                long t = ctx.getSource().getServer().getTicks();
                double deg = Math.toDegrees(angle(t)); deg = ((deg % 360) + 360) % 360;     // 0 = est, 90 = sud
                String[] names = {"vers l'est", "vers le sud-est", "vers le sud", "vers le sud-ouest", "vers l'ouest", "vers le nord-ouest", "vers le nord", "vers le nord-est"};
                String dir = names[(int) Math.round(deg / 45.0) % 8];
                double s = strength(w, t);
                String force = s < 0.4 ? "léger" : s < 0.7 ? "modéré" : "fort";
                ctx.getSource().sendFeedback(() -> Text.literal("Vent " + force + " soufflant " + dir + ". Tes jupes, rubans et capes s'envolent !"), false);
                return 1;
            })));
    }
}
