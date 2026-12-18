// Hand-written helpers for the Zero team's move animations.
// The sprite sheets, tags and basic templates are generated into
// src/battle_anim_mmz.c by tools/mmz_team/moves/wire.py.
#include "global.h"
#include "battle_anim.h"
#include "battle_anim_mmz.h"
#include "constants/battle_anim.h"

static void MmzConvergeToAttacker(struct Sprite *sprite);
static void MmzScatterFromTarget(struct Sprite *sprite);
static void MmzHoldOnMon(struct Sprite *sprite);
static void MmzHoldOnMon_Step(struct Sprite *sprite);

#define MMZ_TEMPLATE(name, tag, size, anims_, cb)                   \
const struct SpriteTemplate name =                                  \
{                                                                   \
    .tileTag = tag,                                                 \
    .paletteTag = tag,                                              \
    .oam = &gOamData_AffineOff_ObjNormal_##size,                    \
    .anims = anims_,                                                \
    .images = NULL,                                                 \
    .affineAnims = gDummySpriteAffineAnimTable,                     \
    .callback = cb,                                                 \
}

// Charge Slash turn one: particles drawn in toward the attacker.
MMZ_TEMPLATE(gMmzChargeParticleConvergeTemplate, ANIM_TAG_MMZ_CHARGE_SLASH_CHARGE_PARTICLE, 16x16,
             gMmzAnims_charge_slash_charge_particle_Loop, MmzConvergeToAttacker);
// Nova Cannon: gold orb gathered at the attacker.
MMZ_TEMPLATE(gMmzNovaOrbHoldTemplate, ANIM_TAG_MMZ_NOVA_CANNON_CHARGE_ORB, 32x32,
             gMmzAnims_nova_cannon_charge_orb_Loop, MmzHoldOnMon);
// Scatter effects that fly out from the target.
MMZ_TEMPLATE(gMmzDragonSparkScatterTemplate, ANIM_TAG_MMZ_DRAGON_SABER_SPARK, 16x16,
             gMmzAnims_dragon_saber_spark_Loop, MmzScatterFromTarget);
MMZ_TEMPLATE(gMmzFrostShardScatterTemplate, ANIM_TAG_MMZ_FROST_LANCE_FROST_SHARD, 8x8,
             gMmzAnims_frost_lance_frost_shard_Loop, MmzScatterFromTarget);
MMZ_TEMPLATE(gMmzMirrorShardScatterTemplate, ANIM_TAG_MMZ_MIRROR_BEAM_MIRROR_SHARD, 16x16,
             gMmzAnims_mirror_beam_mirror_shard_Loop, MmzScatterFromTarget);
// Sprites that loop in place for a set time.
MMZ_TEMPLATE(gMmzSeraphHaloHoldTemplate, ANIM_TAG_MMZ_SERAPH_RAY_HALO, 64x32,
             gMmzAnims_seraph_ray_halo_Loop, MmzHoldOnMon);
MMZ_TEMPLATE(gMmzLeafSwirlHoldTemplate, ANIM_TAG_MMZ_LEAF_TEMPEST_SWIRL, 32x32,
             gMmzAnims_leaf_tempest_swirl_Loop, MmzHoldOnMon);
MMZ_TEMPLATE(gMmzTidalSpiralHoldTemplate, ANIM_TAG_MMZ_TIDAL_SPIRAL_SPIRAL, 32x32,
             gMmzAnims_tidal_spiral_spiral_Loop, MmzHoldOnMon);
MMZ_TEMPLATE(gMmzStormCycloneHoldTemplate, ANIM_TAG_MMZ_STORM_SEVER_CYCLONE, 32x64,
             gMmzAnims_storm_sever_cyclone_Loop, MmzHoldOnMon);
MMZ_TEMPLATE(gMmzVoidRiftHoldTemplate, ANIM_TAG_MMZ_VOID_STRIKE_RIFT, 32x64,
             gMmzAnims_void_strike_rift_Once, MmzHoldOnMon);

// arg 0: start x offset from the attacker
// arg 1: start y offset from the attacker
// arg 2: duration
static void MmzConvergeToAttacker(struct Sprite *sprite)
{
    InitSpritePosToAnimAttacker(sprite, TRUE);
    sprite->data[0] = gBattleAnimArgs[2];
    sprite->data[2] = GetBattlerSpriteCoord(gBattleAnimAttacker, BATTLER_COORD_X_2);
    sprite->data[4] = GetBattlerSpriteCoord(gBattleAnimAttacker, BATTLER_COORD_Y_PIC_OFFSET);
    sprite->callback = StartAnimLinearTranslation;
    StoreSpriteCallbackInData6(sprite, DestroyAnimSprite);
}

// arg 0: start x offset from the target
// arg 1: start y offset from the target
// arg 2: x distance to travel (away from the attacker when positive)
// arg 3: y distance to travel
// arg 4: duration
static void MmzScatterFromTarget(struct Sprite *sprite)
{
    InitSpritePosToAnimTarget(sprite, TRUE);
    if (GetBattlerSide(gBattleAnimAttacker) != B_SIDE_PLAYER)
        gBattleAnimArgs[2] = -gBattleAnimArgs[2];
    sprite->data[0] = gBattleAnimArgs[4];
    sprite->data[2] = sprite->x + gBattleAnimArgs[2];
    sprite->data[4] = sprite->y + gBattleAnimArgs[3];
    sprite->callback = StartAnimLinearTranslation;
    StoreSpriteCallbackInData6(sprite, DestroyAnimSprite);
}

// arg 0: x offset
// arg 1: y offset
// arg 2: 0 = on the attacker, 1 = on the target
// arg 3: frames to stay on screen
static void MmzHoldOnMon(struct Sprite *sprite)
{
    if (gBattleAnimArgs[2] == 0)
        InitSpritePosToAnimAttacker(sprite, TRUE);
    else
        InitSpritePosToAnimTarget(sprite, TRUE);
    sprite->data[0] = gBattleAnimArgs[3];
    sprite->callback = MmzHoldOnMon_Step;
}

static void MmzHoldOnMon_Step(struct Sprite *sprite)
{
    if (sprite->data[0]-- <= 0)
        DestroyAnimSprite(sprite);
}
