package com.girlmod;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

/**
 * Cycle (règles), grossesse et remèdes. Version "jeu" : un jour Minecraft = un jour de cycle.
 * Cycle de 8 jours : règles les 2 premiers jours, SPM les 2 derniers. Grossesse : 9 jours, 3 trimestres.
 * Remèdes : effet Réconfort (bouillotte tenue en main, tisane, chocolat chaud, antidouleur, vitamines, câlin, pique-nique).
 * Tout peut être coupé avec /malus off.
 */
public final class CycleManager {
    private CycleManager() {}

    public static final int CYCLE_LEN = 8, PERIOD_DAYS = 2, PREGNANCY_DAYS = 9;
    private static final Random RNG = new Random();
    private static final Map<UUID, Integer> LAST_COUNT = new HashMap<>();
    private static final String[] CRAVINGS = {"minecraft:cookie", "minecraft:pumpkin_pie", "minecraft:sweet_berries", "minecraft:cooked_salmon",
            "minecraft:apple", "minecraft:bread", "girlmod:cupcake_pink", "girlmod:strawberry_cake", "girlmod:ice_cream_pink", "girlmod:donut_strawberry"};

    public static boolean isPregnant(ServerPlayerEntity p) { return p.hasAttached(ModAttachments.PREGNANCY_START); }

    public static void startPregnancy(ServerWorld w, ServerPlayerEntity p, long d) {
        p.setAttached(ModAttachments.PREGNANCY_START, d);
        p.setAttached(ModAttachments.NOTICE_DAY, -1L);
        RomanceManager.scene(p, "Quelques semaines plus tard...", "Tu attends un bébé ♥");
        RomanceManager.info(p, "Tu es enceinte ! 9 jours, 3 trimestres : les symptômes augmentent. Repose-toi, mange bien (vitamines, tisane), laisse ton conjoint t'aider. /cycle pour suivre, /malus off pour désactiver les maluses.");
    }

    // ------------------------------------------------------------------ utilitaires
    private static void maybe(ServerPlayerEntity p, net.minecraft.registry.entry.RegistryEntry<net.minecraft.entity.effect.StatusEffect> e,
                              int ticks, int amp, int chance, boolean helped) {
        if (RNG.nextInt(100) < chance && !(helped && RNG.nextBoolean())) p.addStatusEffect(new StatusEffectInstance(e, ticks, amp, true, true, true));
    }

    private static boolean consumePad(ServerPlayerEntity p) {
        Item pad = Registries.ITEM.get(Identifier.of(GirlMod.MOD_ID, "hygiene_pack"));
        for (int i = 0; i < p.getInventory().size(); i++) {
            ItemStack st = p.getInventory().getStack(i);
            if (st.isOf(pad)) { st.decrement(1); return true; }
        }
        return false;
    }

    private static void partnerCares(ServerWorld w, ServerPlayerEntity p, VillagerEntity partner, String line, String itemId) {
        Suitor ps = partner.getAttached(ModAttachments.SUITOR);
        if (ps != null) RomanceManager.say(p, ps, line);
        if (itemId != null) {
            Item it = Registries.ITEM.get(Identifier.of(itemId));
            partner.dropStack(w, new ItemStack(it));
        }
    }

    private static void newCraving(ServerPlayerEntity p) {
        String id = CRAVINGS[RNG.nextInt(CRAVINGS.length)];
        p.setAttached(ModAttachments.CRAVING, id);
        LAST_COUNT.remove(p.getUuid());
        String name = Registries.ITEM.get(Identifier.of(id)).getName().getString();
        RomanceManager.info(p, "Tu as une envie irrésistible de : " + name + " ! (la manger te fera du bien)");
    }

    private static void checkCraving(ServerPlayerEntity p) {
        String c = p.getAttachedOrElse(ModAttachments.CRAVING, "");
        Item item = c.isEmpty() ? null : Registries.ITEM.get(Identifier.of(c));
        int count = item == null ? 0 : p.getInventory().count(item);
        Integer last = LAST_COUNT.put(p.getUuid(), count);
        if (item != null && last != null && count < last) {
            p.removeAttached(ModAttachments.CRAVING);
            p.addStatusEffect(new StatusEffectInstance(StatusEffects.REGENERATION, 200, 0));
            p.addStatusEffect(new StatusEffectInstance(ModEffects.COMFORT, 2400, 0));
            RomanceManager.info(p, "Ça fait tellement de bien ! Envie satisfaite.");
        }
    }

    // ------------------------------------------------------------------ boucle (toutes les 10 s)
    public static void init() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTicks() % 200 != 0) return;
            for (ServerWorld w : server.getWorlds()) for (ServerPlayerEntity p : w.getPlayers()) tick(w, p);
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> {
            dispatcher.register(CommandManager.literal("cycle").executes(ctx -> {
                ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                ServerWorld w = ctx.getSource().getWorld();
                long d = RomanceManager.day(w);
                boolean off = p.getAttachedOrElse(ModAttachments.NO_MALUS, false);
                if (isPregnant(p)) {
                    int day = (int) (d - p.getAttachedOrElse(ModAttachments.PREGNANCY_START, d));
                    int tri = day < 3 ? 1 : day < 6 ? 2 : 3;
                    String cr = p.getAttachedOrElse(ModAttachments.CRAVING, "");
                    RomanceManager.info(p, "Enceinte : jour " + (day + 1) + "/" + PREGNANCY_DAYS + " (trimestre " + tri + ")."
                            + (cr.isEmpty() ? "" : " Envie : " + Registries.ITEM.get(Identifier.of(cr)).getName().getString() + "."));
                } else {
                    long start = p.getAttachedOrElse(ModAttachments.CYCLE_START, d);
                    int cd = (int) Math.floorMod(d - start, (long) CYCLE_LEN);
                    String phase = cd < PERIOD_DAYS ? "règles (jour " + (cd + 1) + "/" + PERIOD_DAYS + ")" : cd >= CYCLE_LEN - 2 ? "avant les règles (fatigue, fringales)" : "phase normale";
                    RomanceManager.info(p, "Cycle : jour " + (cd + 1) + "/" + CYCLE_LEN + " — " + phase + ".");
                }
                RomanceManager.info(p, "Maluses : " + (off ? "désactivés" : "activés") + ". Remèdes : bouillotte en main, tisane, chocolat chaud, antidouleur, vitamines, câlin.");
                return 1;
            }));
            dispatcher.register(CommandManager.literal("malus")
                .then(CommandManager.literal("off").executes(ctx -> {
                    ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                    p.setAttached(ModAttachments.NO_MALUS, true);
                    RomanceManager.info(p, "Maluses désactivés : le cycle et la grossesse n'auront plus d'effets négatifs.");
                    return 1;
                }))
                .then(CommandManager.literal("on").executes(ctx -> {
                    ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                    p.setAttached(ModAttachments.NO_MALUS, false);
                    RomanceManager.info(p, "Maluses activés.");
                    return 1;
                })));
        });
    }

    private static void tick(ServerWorld w, ServerPlayerEntity p) {
        long d = RomanceManager.day(w);
        if (!p.hasAttached(ModAttachments.CYCLE_START)) p.setAttached(ModAttachments.CYCLE_START, d - RNG.nextInt(CYCLE_LEN));
        boolean off = p.getAttachedOrElse(ModAttachments.NO_MALUS, false);
        boolean comfort = p.hasStatusEffect(ModEffects.COMFORT);
        VillagerEntity partner = RomanceManager.partnerNear(w, p, 10);
        boolean newDay = p.getAttachedOrElse(ModAttachments.NOTICE_DAY, -1L) != d;
        if (newDay) p.setAttached(ModAttachments.NOTICE_DAY, d);

        Long preg = p.getAttached(ModAttachments.PREGNANCY_START);
        if (preg != null) pregnancy(w, p, d, preg, off, comfort, partner, newDay);
        else cycle(w, p, d, off, comfort, partner, newDay);
        checkCraving(p);
    }

    private static void cycle(ServerWorld w, ServerPlayerEntity p, long d, boolean off, boolean comfort, VillagerEntity partner, boolean newDay) {
        long start = p.getAttachedOrElse(ModAttachments.CYCLE_START, d);
        int cd = (int) Math.floorMod(d - start, (long) CYCLE_LEN);
        boolean period = cd < PERIOD_DAYS, pms = cd >= CYCLE_LEN - 2;

        if (newDay) {
            if (period) {
                RomanceManager.info(p, cd == 0 ? "Tes règles commencent. C'est tout à fait normal : prends soin de toi (bouillotte, tisane, chocolat chaud, repos)."
                                                : "Deuxième jour de règles, ça va bientôt passer.");
                if (!off && !consumePad(p)) {
                    p.addStatusEffect(new StatusEffectInstance(StatusEffects.SLOWNESS, 6000, 0));
                    RomanceManager.info(p, "Tu n'as pas de protections hygiéniques sur toi, ça te met mal à l'aise. (3 : laine blanche + 2 papiers)");
                }
                if (partner != null && !off) partnerCares(w, p, partner, "Je t'ai préparé de quoi te réconforter. Repose-toi, je m'occupe de tout.", "girlmod:herbal_tea");
            } else if (pms && !off) {
                RomanceManager.info(p, "Tes règles approchent : un peu de fatigue et des fringales.");
            }
        }
        if (off) return;
        if (period && !comfort) {
            int before = p.getStatusEffects().size();
            maybe(p, StatusEffects.MINING_FATIGUE, 200, 0, 40, partner != null);
            maybe(p, StatusEffects.WEAKNESS, 160, 0, 30, partner != null);
            if (p.getStatusEffects().size() > before && RNG.nextInt(100) < 30)
                RomanceManager.info(p, "Aïe, des crampes... une bouillotte ou une tisane t'aiderait.");
        }
        if (pms) maybe(p, StatusEffects.HUNGER, 160, 0, 25, false);
    }

    private static void pregnancy(ServerWorld w, ServerPlayerEntity p, long d, long start, boolean off, boolean comfort, VillagerEntity partner, boolean newDay) {
        int day = (int) (d - start);
        if (day >= PREGNANCY_DAYS) { birth(w, p, d, off, partner); return; }
        int tri = day < 3 ? 1 : day < 6 ? 2 : 3;
        if (newDay) {
            if (day == 3) RomanceManager.scene(p, "Deuxième trimestre", "Les nausées s'apaisent, mais la fatigue s'installe");
            else if (day == 6) RomanceManager.scene(p, "Troisième trimestre", "Bientôt la naissance : ménage-toi !");
            else RomanceManager.info(p, "Grossesse : jour " + (day + 1) + "/" + PREGNANCY_DAYS + " (trimestre " + tri + ").");
            if (tri >= 2) newCraving(p);
            if (partner != null) {
                String cr = p.getAttachedOrElse(ModAttachments.CRAVING, "");
                boolean bring = !cr.isEmpty() && RNG.nextBoolean();
                partnerCares(w, p, partner, bring ? "J'ai pensé que tu aurais envie de ça. Comment tu te sens ?" : "Je suis là si tu as besoin de quoi que ce soit.", bring ? cr : null);
            }
        }
        if (off || comfort) return;
        boolean help = partner != null;
        if (tri == 1) {
            maybe(p, StatusEffects.NAUSEA, 120, 0, 30, help);
            maybe(p, StatusEffects.MINING_FATIGUE, 160, 0, 25, help);
        } else if (tri == 2) {
            maybe(p, StatusEffects.SLOWNESS, 300, 0, 50, help);
            maybe(p, StatusEffects.HUNGER, 160, 0, 25, help);
        } else {
            maybe(p, StatusEffects.SLOWNESS, 300, 0, 100, help);
            maybe(p, StatusEffects.SLOWNESS, 160, 1, 30, help);
            maybe(p, StatusEffects.WEAKNESS, 200, 0, 30, help);
        }
    }

    private static void birth(ServerWorld w, ServerPlayerEntity p, long d, boolean off, VillagerEntity partner) {
        String baby = RomanceManager.spawnBabyAt(w, p, d);
        p.removeAttached(ModAttachments.PREGNANCY_START);
        p.removeAttached(ModAttachments.CRAVING);
        p.setAttached(ModAttachments.CYCLE_START, d + 5 - CYCLE_LEN);   // les règles reviennent dans quelques jours
        RomanceManager.scene(p, "Un bébé est né !", baby == null ? "Félicitations !" : baby);
        RomanceManager.info(p, "Félicitations ! Après l'accouchement, il te faut un peu de repos.");
        if (!off) {
            p.addStatusEffect(new StatusEffectInstance(StatusEffects.SLOWNESS, 1200, 0));
            p.addStatusEffect(new StatusEffectInstance(StatusEffects.WEAKNESS, 1200, 0));
        }
        if (partner != null) partnerCares(w, p, partner, "Il est magnifique... Je suis tellement fier de toi.", null);
    }
}
