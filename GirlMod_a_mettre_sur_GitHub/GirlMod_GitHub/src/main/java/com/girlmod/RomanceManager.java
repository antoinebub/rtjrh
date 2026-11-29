package com.girlmod;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.network.packet.s2c.play.SubtitleS2CPacket;
import net.minecraft.network.packet.s2c.play.TitleFadeS2CPacket;
import net.minecraft.network.packet.s2c.play.TitleS2CPacket;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.MutableText;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;

import java.util.List;
import java.util.Random;
import java.util.UUID;

/**
 * Romance : tous les villageois deviennent des prétendants (prénom, personnalité, affection).
 * Étapes : inconnu → ami → crush → déclaration → couple → mariage → grossesse → bébé.
 * On interagit par Maj + clic droit sur un villageois.
 */
public final class RomanceManager {
    private RomanceManager() {}
    private static final Random RNG = new Random();

    // activités quotidiennes (bits de Suitor.acts)
    static final int HUG = 1, DATE = 2, CHEEK = 4, KISS = 8, DANCE = 16, STARS = 32, PICNIC = 64, SERENADE = 128, ANNIV = 256;

    // ------------------------------------------------------------------ outils
    public static long day(ServerWorld w) { return w.getServer().getOverworld().getTime() / 24000L; }

    private static MutableText tag(Suitor s) { return Text.literal(s.name + " : ").formatted(Formatting.LIGHT_PURPLE); }
    static void say(ServerPlayerEntity p, Suitor s, String line) { p.sendMessage(tag(s).append(Text.literal(line).formatted(Formatting.WHITE)), false); }
    static void info(ServerPlayerEntity p, String line) { p.sendMessage(Text.literal("♥ " + line).formatted(Formatting.GRAY, Formatting.ITALIC), false); }
    /** Petite scène en plein écran (titre + sous-titre). */
    static void scene(ServerPlayerEntity p, String title, String subtitle) {
        p.networkHandler.sendPacket(new TitleFadeS2CPacket(10, 60, 20));
        p.networkHandler.sendPacket(new SubtitleS2CPacket(Text.literal(subtitle).formatted(Formatting.LIGHT_PURPLE)));
        p.networkHandler.sendPacket(new TitleS2CPacket(Text.literal(title).formatted(Formatting.GOLD)));
    }
    static void hearts(ServerWorld w, VillagerEntity v, int n) {
        w.spawnParticles(ParticleTypes.HEART, v.getX(), v.getY() + v.getHeight() + 0.2, v.getZ(), n, 0.3, 0.2, 0.3, 0.02);
    }
    private static void sound(VillagerEntity v, boolean yes) {
        v.playSound(yes ? SoundEvents.ENTITY_VILLAGER_CELEBRATE : SoundEvents.ENTITY_VILLAGER_NO, 1.0f, 1.0f);
    }
    private static boolean done(Suitor s, long d, int bit) {
        if (s.actDay != d) { s.actDay = d; s.acts = 0; }
        return (s.acts & bit) != 0;
    }
    private static void mark(Suitor s, int bit) { s.acts |= bit; }
    private static boolean night(ServerWorld w) { long t = w.getTimeOfDay() % 24000L; return t >= 13000 && t <= 23000; }

    static void refreshName(VillagerEntity v, Suitor s) {
        String suffix = ""; Formatting col = Formatting.WHITE;
        if (s.stage == Suitor.CHILD) { suffix = " (enfant)"; col = Formatting.AQUA; }
        else if (s.stage >= Suitor.DATING) { suffix = " ♥"; col = Formatting.GOLD; }
        else if (s.stage >= Suitor.CRUSH) { suffix = " ♥"; col = Formatting.LIGHT_PURPLE; }
        v.setCustomName(Text.literal(s.name + suffix).formatted(col));
        v.setCustomNameVisible(true);
    }
    static void save(VillagerEntity v, Suitor s) { v.setAttached(ModAttachments.SUITOR, s); refreshName(v, s); }

    /** Donne une personnalité au villageois s'il n'en a pas encore (jamais pour un bébé). */
    public static Suitor ensure(VillagerEntity v) {
        Suitor s = v.getAttached(ModAttachments.SUITOR);
        if (s != null) return s;
        if (v.isBaby()) return null;
        Random r = new Random(v.getUuid().getLeastSignificantBits());
        s = Suitor.fresh(Personas.NAMES[r.nextInt(Personas.NAMES.length)], r.nextInt(Personas.COUNT));
        save(v, s);
        return s;
    }

    static void gain(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s, int n) {
        s.affection = Math.max(0, Math.min(100, s.affection + n));
        if (n > 0) { hearts(w, v, Math.min(5, n)); if (s.player.isEmpty()) s.player = p.getUuidAsString(); }
        long d = day(w);
        if (s.stage == Suitor.STRANGER && s.affection >= 20) {
            s.stage = Suitor.FRIEND; s.stageDay = d;
            say(p, s, "Ravi de te connaître, " + p.getName().getString() + " !");
        }
        if (s.stage == Suitor.FRIEND && s.affection >= 45) {
            s.stage = Suitor.CRUSH; s.stageDay = d;
            info(p, s.name + " rougit en te voyant... il semble avoir un faible pour toi.");
        }
        if (s.stage == Suitor.CRUSH && s.affection < 35) s.stage = Suitor.FRIEND;
        if (s.stage == Suitor.FRIEND && s.affection < 12) s.stage = Suitor.STRANGER;
        save(v, s);
    }

    // ------------------------------------------------------------------ actions du menu
    static void talk(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        String line = Personas.pick(Personas.TALK[s.persona], RNG);
        if (s.stage >= Suitor.DATING) line = "Mon cœur, " + Character.toLowerCase(line.charAt(0)) + line.substring(1);
        say(p, s, line);
        if (s.talkDay != d) { s.talkDay = d; gain(w, p, v, s, 3); }
        else say(p, s, "On a déjà bien discuté aujourd'hui, mais ça fait toujours plaisir !");
    }

    static void gift(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        ItemStack st = p.getMainHandStack();
        if (st.isEmpty()) { info(p, "Tiens un objet en main pour le lui offrir."); return; }
        if (st.isOf(ModItems.RING)) { info(p, "Cette bague est réservée à une demande en mariage."); return; }
        long d = day(w);
        if (s.giftDay != d) { s.giftDay = d; s.gifts = 0; }
        if (s.gifts >= 2) { say(p, s, "Tu es adorable, mais j'ai déjà reçu plein de cadeaux aujourd'hui !"); return; }
        int pts = 1;
        for (Item it : Personas.LOVES[s.persona]) if (st.isOf(it)) pts = 8;
        if (pts < 8) for (Item it : Personas.UNIVERSAL) if (st.isOf(it)) pts = 6;
        if (pts < 6 && ModItems.CUTE.contains(st.getItem())) pts = 5;
        st.decrement(1); s.gifts++;
        say(p, s, pts >= 8 ? "C'est exactement ce que j'adore ! Comment as-tu deviné ?!" : pts >= 5 ? "Oh, c'est adorable ! Merci !" : "Merci... c'est gentil.");
        gain(w, p, v, s, pts);
        sound(v, pts >= 5);
    }

    static void flirt(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        if (s.stage < Suitor.FRIEND) { say(p, s, "On se connaît à peine !"); return; }
        long d = day(w);
        if (s.flirtDay != d) { s.flirtDay = d; s.flirts = 0; }
        if (s.flirts >= 3) { say(p, s, "Doucement, tu vas me faire tourner la tête !"); return; }
        s.flirts++;
        int chance = Math.min(90, 25 + s.affection * 6 / 10);
        if (RNG.nextInt(100) < chance) { say(p, s, Personas.pick(Personas.FLIRT_OK, RNG)); gain(w, p, v, s, 4); }
        else { say(p, s, Personas.pick(Personas.FLIRT_FAIL, RNG)); gain(w, p, v, s, -1); }
    }

    static void answer(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s, boolean accept) {
        if (s.stage != Suitor.CONFESSION) return;
        long d = day(w);
        if (accept) {
            if (!p.getAttachedOrElse(ModAttachments.PARTNER, "").isEmpty()) { info(p, "Tu es déjà en couple. Rompre d'abord, ou refuse gentiment."); return; }
            s.stage = Suitor.DATING; s.stageDay = d; s.player = p.getUuidAsString(); s.affection = Math.max(s.affection, 75);
            p.setAttached(ModAttachments.PARTNER, v.getUuidAsString());
            say(p, s, "Vraiment ?! Je suis l'homme le plus heureux du monde !");
            info(p, "Vous êtes maintenant en couple ! Il te suivra, t'offrira un petit cadeau chaque jour et te donnera du courage.");
            scene(p, "♥ En couple ♥", "Toi et " + s.name);
            hearts(w, v, 12); sound(v, true);
        } else {
            s.stage = Suitor.FRIEND; s.stageDay = d; s.affection = Math.max(0, s.affection - 15);
            say(p, s, "Oh... d'accord. Je comprends. On reste amis ?");
            sound(v, false);
        }
        save(v, s);
    }

    // --- tendresse
    static void cheek(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        if (s.stage < Suitor.CRUSH) { say(p, s, "Oh ! Euh... on se connaît à peine, laisse-moi un peu de temps."); return; }
        long d = day(w);
        say(p, s, Personas.pick(Personas.CHEEK, RNG));
        hearts(w, v, 6);
        if (!done(s, d, CHEEK)) { mark(s, CHEEK); gain(w, p, v, s, 2); } else save(v, s);
    }

    static void hug(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        say(p, s, Personas.pick(Personas.HUG, RNG));
        p.addStatusEffect(new StatusEffectInstance(StatusEffects.REGENERATION, 200, 0));
        p.addStatusEffect(new StatusEffectInstance(ModEffects.COMFORT, 3600, 0));   // un câlin apaise
        if (!done(s, d, HUG)) { mark(s, HUG); gain(w, p, v, s, 2); } else { hearts(w, v, 4); save(v, s); }
    }

    static void kiss(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        say(p, s, Personas.pick(Personas.KISS, RNG));
        scene(p, "♥", "Un doux baiser...");
        p.addStatusEffect(new StatusEffectInstance(ModEffects.CHARM, 3600, 0));
        hearts(w, v, 12); sound(v, true);
        if (!done(s, d, KISS)) { mark(s, KISS); gain(w, p, v, s, 3); } else save(v, s);
    }

    static void dance(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        say(p, s, Personas.pick(Personas.DANCE, RNG));
        scene(p, "♪", "Une danse lente, rien que vous deux");
        w.spawnParticles(ParticleTypes.NOTE, v.getX(), v.getY() + 2, v.getZ(), 10, 0.8, 0.5, 0.8, 1.0);
        p.addStatusEffect(new StatusEffectInstance(ModEffects.GRACE, 2400, 0));
        if (!done(s, d, DANCE)) { mark(s, DANCE); gain(w, p, v, s, 3); } else save(v, s);
    }

    static void stars(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        if (!night(w)) { say(p, s, "Il fait encore jour... attendons la nuit pour voir les étoiles ?"); return; }
        long d = day(w);
        say(p, s, Personas.pick(Personas.STARS, RNG));
        scene(p, "✦", "Sous les étoiles, côte à côte");
        w.spawnParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 2.5, p.getZ(), 20, 1.5, 0.8, 1.5, 0.02);
        p.addStatusEffect(new StatusEffectInstance(StatusEffects.LUCK, 6000, 0));
        if (!done(s, d, STARS)) { mark(s, STARS); gain(w, p, v, s, 4); } else save(v, s);
    }

    static void picnic(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        ItemStack st = p.getMainHandStack();
        if (!st.contains(DataComponentTypes.FOOD)) { info(p, "Tiens de quoi manger en main pour le pique-nique (pain, pomme, gâteau...)."); return; }
        long d = day(w);
        st.decrement(1);
        say(p, s, Personas.pick(Personas.PICNIC, RNG));
        scene(p, "☀", "Un pique-nique à deux");
        w.spawnParticles(ParticleTypes.HAPPY_VILLAGER, v.getX(), v.getY() + 1, v.getZ(), 12, 0.8, 0.5, 0.8, 0.0);
        p.addStatusEffect(new StatusEffectInstance(StatusEffects.REGENERATION, 400, 0));
        p.addStatusEffect(new StatusEffectInstance(ModEffects.COMFORT, 3600, 0));
        if (!done(s, d, PICNIC)) { mark(s, PICNIC); gain(w, p, v, s, 4); } else save(v, s);
    }

    static void serenade(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        say(p, s, Personas.pick(Personas.SERENADE, RNG));
        w.spawnParticles(ParticleTypes.NOTE, v.getX(), v.getY() + 2, v.getZ(), 12, 0.6, 0.4, 0.6, 1.0);
        p.addStatusEffect(new StatusEffectInstance(ModEffects.CHARM, 2400, 0));
        if (!done(s, d, SERENADE)) { mark(s, SERENADE); gain(w, p, v, s, 3); } else save(v, s);
    }

    static void date(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        if (done(s, d, DATE)) { say(p, s, "On a déjà passé une belle journée ensemble, on remet ça demain ?"); return; }
        mark(s, DATE);
        say(p, s, Personas.pick(Personas.DATE, RNG));
        p.addStatusEffect(new StatusEffectInstance(ModEffects.GRACE, 3600, 0));
        p.addStatusEffect(new StatusEffectInstance(ModEffects.CHARM, 3600, 0));
        info(p, "Rendez-vous réussi : Grâce et Charme pendant 3 minutes.");
        gain(w, p, v, s, 5); hearts(w, v, 8);
    }

    static void propose(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        if (!p.getMainHandStack().isOf(ModItems.RING)) { info(p, "Il te faut une bague de fiançailles en main (or + diamant)."); return; }
        if (s.affection < 90) { say(p, s, "Je t'aime, mais... laisse-nous encore un peu de temps (affection 90 requise)."); return; }
        if (d - s.stageDay < 3) { say(p, s, "C'est très tôt ! Attendons encore " + (3 - (d - s.stageDay)) + " jour(s)."); return; }
        p.getMainHandStack().decrement(1);
        s.stage = Suitor.MARRIED; s.stageDay = d;
        say(p, s, "Oui ! Mille fois oui ! Je veux passer ma vie avec toi !");
        scene(p, "♥ Mariage ♥", "Toi et " + s.name + " êtes mariés !");
        w.spawnParticles(ParticleTypes.FIREWORK, v.getX(), v.getY() + 1.5, v.getZ(), 40, 0.8, 0.8, 0.8, 0.1);
        hearts(w, v, 20); sound(v, true);
        save(v, s);
    }

    /** Le couple marié décide d'avoir un bébé : début de la grossesse (voir CycleManager). */
    static void askBaby(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        long d = day(w);
        if (CycleManager.isPregnant(p)) { say(p, s, "On attend déjà un bébé, prends soin de toi !"); return; }
        if (p.getAttachedOrElse(ModAttachments.KIDS, 0) >= 3) { say(p, s, "Notre famille est déjà bien remplie, non ?"); return; }
        if (d - s.stageDay < 2) { say(p, s, "Profitons d'abord d'être mariés quelques jours."); return; }
        say(p, s, "Un bébé ? Je serais tellement heureux ! On le fait ensemble, à notre rythme.");
        hearts(w, v, 10);
        CycleManager.startPregnancy(w, p, d);
        save(v, s);
    }

    static void breakup(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s) {
        s.stage = Suitor.FRIEND; s.affection = 30; s.player = ""; s.babyDue = 0; s.stageDay = day(w);
        p.removeAttached(ModAttachments.PARTNER);
        say(p, s, "Je... je comprends. Prends soin de toi.");
        sound(v, false); save(v, s);
    }

    /** Fait naître un bébé près de la joueuse. Retourne son prénom. */
    static String spawnBabyAt(ServerWorld w, ServerPlayerEntity p, long d) {
        VillagerEntity baby = EntityType.VILLAGER.create(w, SpawnReason.EVENT);
        if (baby == null) return null;
        boolean girl = RNG.nextBoolean();
        String nm = Personas.pick(girl ? Personas.GIRL_KIDS : Personas.BOY_KIDS, RNG);
        baby.setBreedingAge(-24000);
        baby.setPosition(p.getX() + 1, p.getY(), p.getZ() + 1);
        Suitor ks = new Suitor(nm, 0, 100, Suitor.CHILD, p.getUuidAsString(), d, -1, -1, 0, -1, 0, -1, 0, -1, 0);
        baby.setAttached(ModAttachments.SUITOR, ks);
        refreshName(baby, ks);
        w.spawnEntity(baby);
        p.setAttached(ModAttachments.KIDS, p.getAttachedOrElse(ModAttachments.KIDS, 0) + 1);
        w.spawnParticles(ParticleTypes.FIREWORK, p.getX(), p.getY() + 1.5, p.getZ(), 40, 0.8, 0.8, 0.8, 0.1);
        w.spawnParticles(ParticleTypes.HEART, p.getX(), p.getY() + 1.8, p.getZ(), 20, 0.6, 0.4, 0.6, 0.02);
        return nm + (girl ? " (une fille)" : " (un garçon)");
    }

    /** Le conjoint (villageois) de la joueuse s'il est proche, sinon null. */
    static VillagerEntity partnerNear(ServerWorld w, ServerPlayerEntity p, double range) {
        String id = p.getAttachedOrElse(ModAttachments.PARTNER, "");
        if (id.isEmpty()) return null;
        try {
            var e = w.getEntity(UUID.fromString(id));
            if (e instanceof VillagerEntity v && v.isAlive() && v.squaredDistanceTo(p) < range * range) return v;
        } catch (IllegalArgumentException ignored) {}
        return null;
    }

    // ------------------------------------------------------------------ vie du village (toutes les 5 s)
    private static void process(ServerWorld w, ServerPlayerEntity p, VillagerEntity v, Suitor s, long d) {
        if (s.stage == Suitor.CHILD) return;
        String pid = p.getUuidAsString();
        if (!s.player.isEmpty() && !s.player.equals(pid)) return;
        double d2 = v.squaredDistanceTo(p);

        if (s.stage < Suitor.CRUSH && d2 < 144 && RNG.nextInt(100) < 20) gain(w, p, v, s, 1);   // attirance naturelle
        if (s.stage >= Suitor.CRUSH && d2 < 100 && RNG.nextInt(100) < 40) hearts(w, v, 1);

        // jalousie : elle est en couple avec quelqu'un d'autre
        String partner = p.getAttachedOrElse(ModAttachments.PARTNER, "");
        if ((s.stage == Suitor.CRUSH || s.stage == Suitor.CONFESSION) && !partner.isEmpty() && !partner.equals(v.getUuidAsString())) {
            if (s.eventDay != d && d2 < 400) {
                s.eventDay = d;
                if (s.stage == Suitor.CONFESSION) { s.stage = Suitor.FRIEND; info(p, s.name + " t'a vue avec quelqu'un d'autre et renonce à se déclarer..."); }
                else info(p, s.name + " semble triste de te voir avec quelqu'un d'autre...");
                s.affection = Math.max(0, s.affection - 2);
                w.spawnParticles(ParticleTypes.FALLING_WATER, v.getX(), v.getY() + 1.8, v.getZ(), 6, 0.2, 0.1, 0.2, 0.0);
                save(v, s);
            }
            return;
        }

        if (s.stage == Suitor.CRUSH) {
            if (s.eventDay != d && d2 < 400) {
                s.eventDay = d; v.getNavigation().startMovingTo(p, 0.6);
                say(p, s, Personas.pick(Personas.COMPLIMENTS, RNG)); save(v, s);
            }
            if (s.affection >= 60 && d - s.stageDay >= 2 && d2 < 400) {
                s.stage = Suitor.CONFESSION; s.stageDay = d; save(v, s);
                info(p, s.name + " veut te parler ! Fais Maj + clic droit sur lui.");
            }
        } else if (s.stage == Suitor.CONFESSION) {
            if (s.eventDay != d && d2 < 400) {
                s.eventDay = d; v.getNavigation().startMovingTo(p, 0.7); save(v, s);
                info(p, s.name + " te regarde, l'air nerveux... (Maj + clic droit sur lui)");
            }
            if (d - s.stageDay >= 4) {
                s.stage = Suitor.FRIEND; s.affection = Math.max(0, s.affection - 20); save(v, s);
                info(p, s.name + " a perdu courage... il reste ton ami.");
            }
        } else if (s.stage >= Suitor.DATING) {
            if (!partner.equals(v.getUuidAsString())) { s.stage = Suitor.FRIEND; s.player = ""; save(v, s); return; }
            if (d2 > 36 && d2 < 576) v.getNavigation().startMovingTo(p, 0.7);
            else if (d2 >= 576) v.setPosition(p.getX() + 1, p.getY(), p.getZ() + 1);
            if (d2 < 100) {
                p.addStatusEffect(new StatusEffectInstance(ModEffects.BLOOM, 200, 0, true, false, true));
                p.addStatusEffect(new StatusEffectInstance(ModEffects.GRACE, 200, 0, true, false, true));
                if (s.eventDay != d) {
                    s.eventDay = d;
                    v.dropStack(w, new ItemStack(Personas.DAILY_GIFT_ITEMS[RNG.nextInt(Personas.DAILY_GIFT_ITEMS.length)]));
                    say(p, s, Personas.pick(Personas.GIFTS_DAILY, RNG));
                    gain(w, p, v, s, 1);
                }
                // anniversaire tous les 10 jours dans l'étape actuelle
                long since = d - s.stageDay;
                if (since > 0 && since % 10 == 0 && !done(s, d, ANNIV)) {
                    mark(s, ANNIV);
                    scene(p, "♥ Anniversaire ♥", since + " jours ensemble avec " + s.name);
                    if (!ModItems.CUTE.isEmpty()) v.dropStack(w, new ItemStack(ModItems.CUTE.get(RNG.nextInt(ModItems.CUTE.size()))));
                    say(p, s, "Déjà " + since + " jours ! Voici un petit cadeau pour fêter ça.");
                    gain(w, p, v, s, 5);
                }
            }
        }
    }

    // ------------------------------------------------------------------ branchement
    public static void init() {
        ServerEntityEvents.ENTITY_LOAD.register((entity, world) -> { if (entity instanceof VillagerEntity v) ensure(v); });

        // Maj + clic droit sur un villageois = menu romance
        UseEntityCallback.EVENT.register((player, world, hand, entity, hit) -> {
            if (!player.isSneaking() || !(entity instanceof VillagerEntity v)) return ActionResult.PASS;
            if (player instanceof ServerPlayerEntity sp && world instanceof ServerWorld sw && hand == Hand.MAIN_HAND) {
                Suitor s = ensure(v);
                if (s == null) { info(sp, "Il est trop petit pour ça !"); return ActionResult.SUCCESS; }
                if (s.stage == Suitor.CHILD) { say(sp, s, "Maman ! *sourit*"); hearts(sw, v, 4); return ActionResult.SUCCESS; }
                if (!s.player.isEmpty() && !s.player.equals(sp.getUuidAsString())) { say(sp, s, "Excuse-moi, j'ai déjà quelqu'un dans mon cœur."); return ActionResult.SUCCESS; }
                SuitorMenu.open(sp, sw, v);
            }
            return ActionResult.SUCCESS;
        });

        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTicks() % 100 != 0) return;
            for (ServerWorld w : server.getWorlds()) {
                long d = day(w);
                for (ServerPlayerEntity p : w.getPlayers()) {
                    List<VillagerEntity> near = w.getEntitiesByType(EntityType.VILLAGER, p.getBoundingBox().expand(40), vv -> vv.isAlive());
                    for (VillagerEntity v : near) { Suitor s = ensure(v); if (s != null) process(w, p, v, s, d); }
                }
            }
        });

        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
            ServerPlayerEntity p = handler.getPlayer();
            if (p.hasAttached(ModAttachments.INTRO)) return;
            p.setAttached(ModAttachments.INTRO, true);
            info(p, "Tu es la seule fille de ce monde... et les villageois te regardent avec curiosité.");
            info(p, "Fais Maj + clic droit sur un villageois pour lui parler. /amour : ta vie amoureuse. /cycle : ton corps et ta santé. /malus off : désactiver les maluses.");
        });

        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (!(entity instanceof VillagerEntity v)) return;
            Suitor s = v.getAttached(ModAttachments.SUITOR);
            if (s == null || s.stage < Suitor.DATING || s.stage == Suitor.CHILD || s.player.isEmpty() || entity.getServer() == null) return;
            try {
                ServerPlayerEntity p = entity.getServer().getPlayerManager().getPlayer(UUID.fromString(s.player));
                if (p != null && p.getAttachedOrElse(ModAttachments.PARTNER, "").equals(v.getUuidAsString())) {
                    p.removeAttached(ModAttachments.PARTNER);
                    info(p, s.name + " n'est plus là... Tu pourras ouvrir ton cœur à nouveau quand tu seras prête.");
                }
            } catch (IllegalArgumentException ignored) {}
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
            dispatcher.register(CommandManager.literal("amour").executes(ctx -> {
                ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                String partner = p.getAttachedOrElse(ModAttachments.PARTNER, "");
                int kids = p.getAttachedOrElse(ModAttachments.KIDS, 0);
                String who = "personne pour l'instant";
                if (!partner.isEmpty()) {
                    who = "quelqu'un (loin d'ici)";
                    for (ServerWorld w : ctx.getSource().getServer().getWorlds()) {
                        var e = w.getEntity(UUID.fromString(partner));
                        if (e instanceof VillagerEntity pv && pv.getAttached(ModAttachments.SUITOR) != null) { who = pv.getAttached(ModAttachments.SUITOR).name; break; }
                    }
                }
                info(p, "Conjoint : " + who + " | Enfants : " + kids);
                return 1;
            }).then(CommandManager.literal("libre").executes(ctx -> {
                ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
                p.removeAttached(ModAttachments.PARTNER);
                info(p, "Ton cœur est de nouveau libre.");
                return 1;
            }))));
    }
}
