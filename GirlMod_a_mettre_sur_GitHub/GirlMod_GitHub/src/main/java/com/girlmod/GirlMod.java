package com.girlmod;

import net.fabricmc.api.ModInitializer;

public class GirlMod implements ModInitializer {
    public static final String MOD_ID = "girlmod";

    @Override
    public void onInitialize() {
        ModAttachments.init();
        ModEffects.init();
        ModItems.init();
        ClothesEffectsHandler.init();
        CosmeticsHandler.init();
        WardrobeCommand.init();
        RomanceManager.init();
        CycleManager.init();
        WindManager.init();
        ClothManager.init();
    }
}
