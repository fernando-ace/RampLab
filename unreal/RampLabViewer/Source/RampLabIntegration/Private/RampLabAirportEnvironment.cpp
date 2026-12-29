#include "RampLabAirportEnvironment.h"

#include "RampLabAirportPlacement.h"
#include "RampLabIntegration.h"
#include "RampLabSimulationSubsystem.h"

#include "Cesium3DTileset.h"
#include "CesiumGeoreference.h"
#include "CesiumIonRasterOverlay.h"
#include "CesiumIonServer.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "ProceduralMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Engine/World.h"
#include "GeomTools.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "MaterialDomain.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

#include "Algo/Reverse.h"

#include <algorithm>
#include <cmath>

namespace {

struct FCesiumTokenResolution { FString Token; FString Source; };

// Periodic gradient noise with warped coordinates produces irregular field
// variation while keeping the world-projected texture seamless.
uint32 FieldHash(int32 X, int32 Y, uint32 Seed)
{
    uint32 H = static_cast<uint32>(X) * 0x9e3779b9u
        ^ static_cast<uint32>(Y) * 0x85ebca6bu ^ Seed;
    H ^= H >> 16;
    H *= 0x7feb352du;
    H ^= H >> 15;
    H *= 0x846ca68bu;
    return H ^ (H >> 16);
}

float FieldGradient(float X, float Y, int32 Period, uint32 Seed)
{
    const int32 IX = FMath::FloorToInt(X), IY = FMath::FloorToInt(Y);
    const float U = X - IX, V = Y - IY;
    const auto Fade = [](float T) { return T * T * T * (T * (T * 6.0f - 15.0f) + 10.0f); };
    const auto Dot = [Period, Seed](int32 A, int32 B, float DX, float DY) {
        const auto Wrap = [Period](int32 N) { return ((N % Period) + Period) % Period; };
        const uint32 H = FieldHash(Wrap(A), Wrap(B), Seed) & 7u;
        constexpr float GX[] = {1, -1, 0, 0, 0.70710678f, -0.70710678f, 0.70710678f, -0.70710678f};
        constexpr float GY[] = {0, 0, 1, -1, 0.70710678f, 0.70710678f, -0.70710678f, -0.70710678f};
        return GX[H] * DX + GY[H] * DY;
    };
    return FMath::Lerp(FMath::Lerp(Dot(IX, IY, U, V), Dot(IX + 1, IY, U - 1, V), Fade(U)),
        FMath::Lerp(Dot(IX, IY + 1, U, V - 1), Dot(IX + 1, IY + 1, U - 1, V - 1), Fade(U)), Fade(V));
}

UTexture2D* CreateDemoFieldColor()
{
    constexpr int32 Size = 512;
    auto* Texture = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
    if (Texture == nullptr || Texture->GetPlatformData() == nullptr) return nullptr;
    Texture->SRGB = true;
    Texture->NeverStream = true;
    Texture->AddressX = TA_Wrap;
    Texture->AddressY = TA_Wrap;
    Texture->Filter = TF_Bilinear;
    auto& Bulk = Texture->GetPlatformData()->Mips[0].BulkData;
    auto* Pixels = static_cast<FColor*>(Bulk.Lock(LOCK_READ_WRITE));
    const auto Byte = [](float C) { return static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(C), 0, 255)); };
    for (int32 Y = 0; Y < Size; ++Y) {
        for (int32 X = 0; X < Size; ++X) {
            const float U = static_cast<float>(X) / Size, V = static_cast<float>(Y) / Size;
            const float A = U + 0.16f * FieldGradient(U * 4, V * 4, 4, 53001u);
            const float B = V + 0.16f * FieldGradient(U * 4, V * 4, 4, 53002u);
            const float Moisture = 0.65f * FieldGradient(A * 5, B * 5, 5, 53003u)
                + 0.35f * FieldGradient(A * 13, B * 13, 13, 53004u);
            const float Growth = 0.70f * FieldGradient(A * 31, B * 31, 31, 53005u)
                + 0.30f * FieldGradient(A * 67, B * 67, 67, 53006u);
            const float Dryness = FMath::Clamp(-Moisture * 2.5f, -1.0f, 1.0f);
            Pixels[Y * Size + X] = FColor(
                Byte(88.0f - 20.0f * Dryness + 10.0f * Growth),
                Byte(103.0f - 19.0f * Dryness + 8.0f * Growth),
                Byte(58.0f - 13.0f * Dryness + 5.0f * Growth));
        }
    }
    Bulk.Unlock();
    Texture->UpdateResource();
    return Texture;
}

// Linear, uncompressed macro color avoids block artifacts in the cooked
// grayscale texture when broad apron variation is amplified.
UTexture2D* CreateDemoApronMacroColor()
{
    constexpr int32 Size = 1024;
    auto* Texture = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
    if (Texture == nullptr || Texture->GetPlatformData() == nullptr) return nullptr;
    Texture->SRGB = false;
    Texture->NeverStream = true;
    Texture->AddressX = TA_Wrap;
    Texture->AddressY = TA_Wrap;
    Texture->Filter = TF_Bilinear;
    auto& Bulk = Texture->GetPlatformData()->Mips[0].BulkData;
    auto* Pixels = static_cast<FColor*>(Bulk.Lock(LOCK_READ_WRITE));
    for (int32 Y = 0; Y < Size; ++Y) {
        for (int32 X = 0; X < Size; ++X) {
            const float U = static_cast<float>(X) / Size;
            const float V = static_cast<float>(Y) / Size;
            const float A = U + 0.035f * FieldGradient(U * 4, V * 4, 4, 53041u);
            const float B = V + 0.035f * FieldGradient(U * 4, V * 4, 4, 53042u);
            const float Tone = 0.72f * FieldGradient(A * 3, B * 3, 3, 53043u)
                + 0.22f * FieldGradient(A * 7, B * 7, 7, 53044u)
                + 0.06f * FieldGradient(A * 13, B * 13, 13, 53045u);
            const uint8 Value = static_cast<uint8>(FMath::Clamp(
                FMath::RoundToInt(127.5f + 52.0f * Tone), 0, 255));
            Pixels[Y * Size + X] = FColor(Value, Value, Value, 255);
        }
    }
    Bulk.Unlock();
    Texture->UpdateResource();
    return Texture;
}

double DemoAirportTerrainBaseHeightMeters(double X, double Y)
{
    const double SideDistance = std::max(std::abs(X) - 900.0, 0.0);
    const double EndDistance = std::max(std::abs(Y) - 1600.0, 0.0);
    const double LandscapeDistance = std::hypot(SideDistance, EndDistance);
    const double ReliefT = FMath::Clamp(LandscapeDistance / 2600.0, 0.0, 1.0);
    const double Relief = ReliefT * ReliefT * (3.0 - 2.0 * ReliefT);
    const double Broad = std::sin(X * 0.00024 + 1.1 * std::cos(Y * 0.00016))
        * std::cos(Y * 0.00021 + 0.7 * std::sin(X * 0.00012));
    const double Secondary = std::sin((X + Y * 0.58) * 0.00068 + 0.6)
        * std::cos((Y - X * 0.34) * 0.00058);
    const double Fine = std::sin((X - Y * 0.31) * 0.00135 + 0.8)
        * std::cos((Y + X * 0.27) * 0.0011);
    const double Elevation = std::max(5.0, 82.0 + Broad * 50.0 + Secondary * 20.0 + Fine * 8.0);
    const double EdgeX = 1.0 - FMath::Clamp((std::abs(X) / 30000.0 - 0.82) / 0.18, 0.0, 1.0);
    const double EdgeY = 1.0 - FMath::Clamp((std::abs(Y) / 25000.0 - 0.82) / 0.18, 0.0, 1.0);
    const auto SmoothEdge = [](double Value) { return Value * Value * (3.0 - 2.0 * Value); };
    return Relief * Elevation * SmoothEdge(EdgeX) * SmoothEdge(EdgeY);
}

double DemoAirportLandscapeRiseMeters(double X, double Y)
{
    const double Distance = std::hypot(std::max(std::abs(X) - 900.0, 0.0),
        std::max(std::abs(Y) - 1600.0, 0.0));
    const auto Smooth = [](double T) {
        T = FMath::Clamp(T, 0.0, 1.0);
        return T * T * (3.0 - 2.0 * T);
    };
    // Use a warped elliptical basin to avoid a rectangular, wall-like
    // horizon. The distance mask keeps the complete operational area flat.
    const double Radius = std::hypot(X / 1450.0, Y / 2400.0);
    const double Warp = 0.20 * std::sin(X * 0.0013 + Y * 0.0007)
        + 0.16 * std::cos(Y * 0.0016 - X * 0.0005);
    const double Basin = Smooth((Radius - 1.20 + Warp) / 1.15);
    const double GradeMask = Smooth(Distance / 650.0);
    const double Edge = (1.0 - Smooth((std::abs(X) - 8500.0) / 1500.0))
        * (1.0 - Smooth((std::abs(Y) - 8500.0) / 1500.0));
    const double Ridges = 0.56
        + 0.23 * std::sin(X * 0.0018 + 0.8 * std::cos(Y * 0.0011))
        + 0.17 * std::cos(Y * 0.0021 - X * 0.0007)
        + 0.10 * std::sin((X - Y * 0.6) * 0.0041);
    return 88.0 * Basin * GradeMask * Ridges * Edge;
}

double DemoAirportTerrainHeightMeters(double X, double Y)
{
    // Tree roots follow the visible overlay where it rises above the base.
    return DemoAirportTerrainBaseHeightMeters(X, Y)
        + FMath::Max(0.0, DemoAirportLandscapeRiseMeters(X, Y) - 3.0);
}

FString ReadTokenFromFile(const FString& Path)
{
    TArray<FString> Lines;
    if (!FFileHelper::LoadFileToStringArray(Lines, *Path)) return {};
    for (FString Line : Lines) {
        Line.TrimStartAndEndInline();
        if (Line.StartsWith(TEXT("export "))) Line.RightChopInline(7);
        const int32 Separator = Line.Find(TEXT("="));
        if (Separator == INDEX_NONE || Line.Left(Separator).TrimStartAndEnd() != TEXT("RAMPLAB_CESIUM_ION_TOKEN")) continue;
        FString Value = Line.RightChop(Separator + 1).TrimStartAndEnd();
        if (Value.StartsWith(TEXT("\"")) || Value.StartsWith(TEXT("'"))) {
            const TCHAR Quote = Value[0];
            const int32 Closing = Value.Find(FString::Chr(Quote), ESearchCase::CaseSensitive, ESearchDir::FromEnd);
            if (Closing > 0) Value = Value.Mid(1, Closing - 1);
        } else {
            const int32 Comment = Value.Find(TEXT("#"));
            if (Comment != INDEX_NONE) Value.LeftInline(Comment);
            Value.TrimStartAndEndInline();
        }
        if (Value.IsEmpty() || Value.Equals(TEXT("your_token_here"), ESearchCase::IgnoreCase)
            || Value.Equals(TEXT("<your-token>"), ESearchCase::IgnoreCase)) return {};
        return Value;
    }
    return {};
}

FString GetPrimaryCheckoutRoot(const FString& CurrentRoot)
{
    const FString GitMarker = FPaths::Combine(CurrentRoot, TEXT(".git"));
    if (IFileManager::Get().DirectoryExists(*GitMarker)) return CurrentRoot;
    FString Marker;
    if (!FFileHelper::LoadFileToString(Marker, *GitMarker)) return {};
    Marker.TrimStartAndEndInline();
    if (!Marker.StartsWith(TEXT("gitdir: "))) return {};
    FString GitDir = Marker.RightChop(8).TrimStartAndEnd();
    if (FPaths::IsRelative(GitDir)) GitDir = FPaths::Combine(CurrentRoot, GitDir);
    GitDir = FPaths::ConvertRelativePathToFull(GitDir);
    FString CommonDir;
    if (!FFileHelper::LoadFileToString(CommonDir, *FPaths::Combine(GitDir, TEXT("commondir")))) return {};
    CommonDir.TrimStartAndEndInline();
    if (FPaths::IsRelative(CommonDir)) CommonDir = FPaths::Combine(GitDir, CommonDir);
    return FPaths::GetPath(FPaths::ConvertRelativePathToFull(CommonDir));
}

FCesiumTokenResolution LoadCesiumToken()
{
    const FString ProjectRoot = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT("..")));
    const FString PrimaryRoot = GetPrimaryCheckoutRoot(ProjectRoot);
    const TPair<FString, FString> RootCandidates[] = {
        {FPaths::Combine(ProjectRoot, TEXT(".local.env")), TEXT("current checkout local environment")},
        {PrimaryRoot.IsEmpty() ? FString() : FPaths::Combine(PrimaryRoot, TEXT(".local.env")), TEXT("primary checkout local environment")},
    };
    for (const auto& Candidate : RootCandidates) {
        FString Token = Candidate.Key.IsEmpty() ? FString() : ReadTokenFromFile(Candidate.Key);
        if (!Token.IsEmpty()) return {MoveTemp(Token), Candidate.Value};
    }
    FString Token = FPlatformMisc::GetEnvironmentVariable(TEXT("RAMPLAB_CESIUM_ION_TOKEN"));
    if (!Token.IsEmpty()) return {MoveTemp(Token), TEXT("process environment")};
    const TPair<FString, FString> SecureCandidates[] = {
        {FPaths::Combine(FPaths::ProjectDir(), TEXT(".env.local")), TEXT("current project local environment")},
        {FPaths::Combine(FPaths::ProjectConfigDir(), TEXT("CesiumIon.local.ini")), TEXT("current secure Cesium configuration")},
        {PrimaryRoot.IsEmpty() ? FString() : FPaths::Combine(PrimaryRoot, TEXT("unreal"), TEXT("RampLabViewer"), TEXT(".env.local")), TEXT("primary checkout local environment")},
        {PrimaryRoot.IsEmpty() ? FString() : FPaths::Combine(PrimaryRoot, TEXT("unreal"), TEXT("RampLabViewer"), TEXT("Config"), TEXT("CesiumIon.local.ini")), TEXT("primary secure Cesium configuration")},
    };
    for (const auto& Candidate : SecureCandidates) {
        FString CandidateToken = Candidate.Key.IsEmpty() ? FString() : ReadTokenFromFile(Candidate.Key);
        if (!CandidateToken.IsEmpty()) return {MoveTemp(CandidateToken), Candidate.Value};
    }
    return {};
}

// Build the small stand-edge cones as batched geometry. These are visual-only
// safety dressing and never participate in the simulator's clearance checks.
struct FStandConeSection {
    TArray<FVector> Vertices;
    TArray<int32> Triangles;
    TArray<FVector> Normals;
    TArray<FVector2D> UVs;

    void AddBand(const FVector& Origin, double Radius0, double Z0, double Radius1,
        double Z1, bool bSquare) {
        constexpr int32 Sides = 24;
        const double DZ = Z1 - Z0;
        const double DR = Radius1 - Radius0;
        for (int32 Side = 0; Side <= Sides; ++Side) {
            const double Angle = 2.0 * UE_PI * Side / Sides;
            const double C = FMath::Cos(Angle), S = FMath::Sin(Angle);
            const double X = bSquare ? FMath::Sign(C) * FMath::Sqrt(FMath::Abs(C)) : C;
            const double Y = bSquare ? FMath::Sign(S) * FMath::Sqrt(FMath::Abs(S)) : S;
            const FVector Normal = FVector(C * DZ, S * DZ, -DR).GetSafeNormal();
            const int32 Index = Vertices.Num();
            Vertices.Add(Origin + FVector(X * Radius0, Y * Radius0, Z0));
            Vertices.Add(Origin + FVector(X * Radius1, Y * Radius1, Z1));
            Normals.Add(Normal);
            Normals.Add(Normal);
            UVs.Add(FVector2D(static_cast<double>(Side) / Sides, 0.0));
            UVs.Add(FVector2D(static_cast<double>(Side) / Sides, 1.0));
            if (Side < Sides) {
                Triangles.Append({Index, Index + 1, Index + 2, Index + 2, Index + 1, Index + 3});
            }
        }
    }
};

UProceduralMeshComponent* CreateStandCones(AActor* Owner, USceneComponent* Parent,
    const FName Name, const TArray<FVector>& Positions, UMaterialInterface* Rubber,
    UMaterialInterface* Orange, UMaterialInterface* Reflective) {
    FStandConeSection Base, Body, Bands;
    for (const FVector& Position : Positions) {
        Base.AddBand(Position, 24.0, 0.0, 25.0, 1.0, true);
        Base.AddBand(Position, 25.0, 1.0, 25.0, 4.0, true);
        Base.AddBand(Position, 25.0, 4.0, 23.0, 5.0, true);
        Base.AddBand(Position, 23.0, 5.0, 13.0, 5.0, true);
        Body.AddBand(Position, 15.0, 5.0, 14.0, 9.0, false);
        Body.AddBand(Position, 14.0, 9.0, 11.6, 20.0, false);
        Bands.AddBand(Position, 11.6, 20.0, 9.8, 29.0, false);
        Body.AddBand(Position, 9.8, 29.0, 7.6, 41.0, false);
        Bands.AddBand(Position, 7.6, 41.0, 6.0, 50.0, false);
        Body.AddBand(Position, 6.0, 50.0, 3.6, 72.0, false);
        Body.AddBand(Position, 3.6, 72.0, 3.6, 74.0, false);
        Body.AddBand(Position, 3.6, 74.0, 2.4, 74.0, false);
    }
    auto* Mesh = NewObject<UProceduralMeshComponent>(Owner, Name);
    Mesh->SetupAttachment(Parent);
    Mesh->SetMobility(EComponentMobility::Static);
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    const FStandConeSection* Sections[] = {&Base, &Body, &Bands};
    UMaterialInterface* Materials[] = {Rubber, Orange, Reflective};
    for (int32 Index = 0; Index < UE_ARRAY_COUNT(Sections); ++Index) {
        const auto& Section = *Sections[Index];
        Mesh->CreateMeshSection_LinearColor(Index, Section.Vertices, Section.Triangles,
            Section.Normals, Section.UVs, {}, {}, false);
        Mesh->SetMaterial(Index, Materials[Index]);
    }
    Mesh->RegisterComponent();
    return Mesh;
}

} // namespace

ARampLabAirportEnvironment::ARampLabAirportEnvironment()
{
    PrimaryActorTick.bCanEverTick = false;
    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("AirportEnvironmentRoot"));
    SceneRoot->SetMobility(EComponentMobility::Static);
    RootComponent = SceneRoot;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    CubeMesh = Cube.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    CylinderMesh = Cylinder.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
    ConeMesh = Cone.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    SphereMesh = Sphere.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> PolyHavenTree(
        TEXT("/Game/Goal53/Environment/SM_PolyHavenTreeSmall02Impostor.SM_PolyHavenTreeSmall02Impostor"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BroadleafTreeLod(
        TEXT("/Game/RampLab/Environment/SM_BroadleafTreeLOD.SM_BroadleafTreeLOD"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BroadleafTree(
        TEXT("/Game/RampLab/Environment/SM_BroadleafTree.SM_BroadleafTree"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> NearFieldBroadleafTree(
        TEXT("/Game/Goal53/Environment/TreeSmall02Runtime/SM_PolyHavenTreeSmall02Runtime.SM_PolyHavenTreeSmall02Runtime"));
    NearFieldBroadleafTreeMesh = NearFieldBroadleafTree.Object;
    BroadleafTreeMesh = PolyHavenTree.Succeeded() ? PolyHavenTree.Object
        : (BroadleafTreeLod.Succeeded() ? BroadleafTreeLod.Object : BroadleafTree.Object);
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> TreeCanopyA(
        TEXT("/Game/Goal53/Environment/MI_PolyHavenTreeCanopy_A.MI_PolyHavenTreeCanopy_A"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> TreeCanopyB(
        TEXT("/Game/Goal53/Environment/MI_PolyHavenTreeCanopy_B.MI_PolyHavenTreeCanopy_B"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> TreeCanopyC(
        TEXT("/Game/Goal53/Environment/MI_PolyHavenTreeCanopy_C.MI_PolyHavenTreeCanopy_C"));
    if (TreeCanopyA.Succeeded() && TreeCanopyB.Succeeded() && TreeCanopyC.Succeeded()) {
        BroadleafTreeMaterials = {TreeCanopyA.Object, TreeCanopyB.Object, TreeCanopyC.Object};
    }
    static ConstructorHelpers::FObjectFinder<UStaticMesh> DemoTerrain(
        TEXT("/Game/RampLab/Environment/SM_DemoAirportTerrain.SM_DemoAirportTerrain"));
    DemoAirportTerrainMesh = DemoTerrain.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0Hangar(
        TEXT("/Game/Goal53/Environment/SM_CC0AircraftHangar.SM_CC0AircraftHangar"));
    Cc0AircraftHangarMesh = Cc0Hangar.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> OriginalHangar(
        TEXT("/Game/Goal53/Environment/SM_RampLabMaintenanceHangar.SM_RampLabMaintenanceHangar"));
    OriginalMaintenanceHangarMesh = OriginalHangar.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> MroHangar(
        TEXT("/Game/Goal53/Environment/SM_RampLabMROHangar.SM_RampLabMROHangar"));
    MroHangarMesh = MroHangar.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> OriginalOpsAnnex(
        TEXT("/Game/Goal53/Environment/SM_RampLabAirsideOpsAnnex.SM_RampLabAirsideOpsAnnex"));
    OriginalAirsideOpsAnnexMesh = OriginalOpsAnnex.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> OriginalCargoHangar(
        TEXT("/Game/Goal53/Environment/SM_RampLabCargoHangar.SM_RampLabCargoHangar"));
    OriginalCargoHangarMesh = OriginalCargoHangar.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> StaticDisplayTurboprop(
        TEXT("/Game/Goal53/Aircraft/SM_CC0RegionalTurbopropAirliner.SM_CC0RegionalTurbopropAirliner"));
    StaticDisplayTurbopropMesh = StaticDisplayTurboprop.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> StaticDisplayRegionalJet(
        TEXT("/Game/Goal53/Aircraft/SM_CC0RegionalJetAirliner.SM_CC0RegionalJetAirliner"));
    StaticDisplayRegionalJetMesh = StaticDisplayRegionalJet.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> StaticDisplayBusinessJet(
        TEXT("/Game/Goal53/Aircraft/SM_CC0MidsizeBusinessJet.SM_CC0MidsizeBusinessJet"));
    StaticDisplayBusinessJetMesh = StaticDisplayBusinessJet.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> GseDepotCanopy(
        TEXT("/Game/Goal53/Environment/SM_RampLabGseDepotCanopy.SM_RampLabGseDepotCanopy"));
    GseDepotCanopyMesh = GseDepotCanopy.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> OriginalTerminal(
        TEXT("/Game/Goal53/Environment/SM_RampLabFboTerminal.SM_RampLabFboTerminal"));
    OriginalFboTerminalMesh = OriginalTerminal.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TerminalConcourse(
        TEXT("/Game/Goal53/Environment/SM_RampLabTerminalConcourse.SM_RampLabTerminalConcourse"));
    TerminalConcourseMesh = TerminalConcourse.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RegionalConcourse(
        TEXT("/Game/Goal53/Environment/SM_RampLabRegionalConcourse.SM_RampLabRegionalConcourse"));
    RegionalConcourseMesh = RegionalConcourse.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CivicTerminal(
        TEXT("/Game/Goal53/Environment/SM_RampLabCivicTerminal.SM_RampLabCivicTerminal"));
    CivicTerminalMesh = CivicTerminal.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ParkedCarSilver(
        TEXT("/Game/Goal53/Environment/ParkedCars/SM_RampLabParkedCarSilver.SM_RampLabParkedCarSilver"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ParkedCarBlue(
        TEXT("/Game/Goal53/Environment/ParkedCars/SM_RampLabParkedCarBlue.SM_RampLabParkedCarBlue"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ParkedCarBurgundy(
        TEXT("/Game/Goal53/Environment/ParkedCars/SM_RampLabParkedCarBurgundy.SM_RampLabParkedCarBurgundy"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ParkedCarGraphite(
        TEXT("/Game/Goal53/Environment/ParkedCars/SM_RampLabParkedCarGraphite.SM_RampLabParkedCarGraphite"));
    TerminalParkedCarMeshes = {ParkedCarSilver.Object, ParkedCarBlue.Object,
        ParkedCarBurgundy.Object, ParkedCarGraphite.Object};
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0Terminal(
        TEXT("/Game/Goal53/Environment/SM_CC0AirportTerminal.SM_CC0AirportTerminal"));
    Cc0AirportTerminalMesh = Cc0Terminal.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0TerminalNoBridges(
        TEXT("/Game/Goal53/Environment/SM_CC0AirportTerminalNoBridges.SM_CC0AirportTerminalNoBridges"));
    Cc0AirportTerminalNoBridgesMesh = Cc0TerminalNoBridges.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0Fence(
        TEXT("/Game/Goal53/Environment/SM_CC0FenceBay.SM_CC0FenceBay"));
    Cc0FenceBayMesh = Cc0Fence.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0PolyHavenFencePanel(
        TEXT("/Game/Goal53/Environment/SM_CC0PolyHavenFencePanel.SM_CC0PolyHavenFencePanel"));
    Cc0PolyHavenFencePanelMesh = Cc0PolyHavenFencePanel.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0Gpu(
        TEXT("/Game/Goal53/GSE/SM_CC0GroundPowerUnit.SM_CC0GroundPowerUnit"));
    Cc0GroundPowerUnitMesh = Cc0Gpu.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0BaggageTug(
        TEXT("/Game/Goal53/GSE/SM_CC0BaggageTug.SM_CC0BaggageTug"));
    Cc0BaggageTugMesh = Cc0BaggageTug.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0BaggageCart(
        TEXT("/Game/Goal53/GSE/SM_CC0BaggageCart.SM_CC0BaggageCart"));
    Cc0BaggageCartMesh = Cc0BaggageCart.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Gpl2GoldhofertPushback(
        TEXT("/Game/Goal53/GSE/SM_GPL2GoldhofertPushback.SM_GPL2GoldhofertPushback"));
    Gpl2GoldhofertPushbackMesh = Gpl2GoldhofertPushback.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Gpl2CateringTruck(
        TEXT("/Game/Goal53/GSE/SM_GPL2CateringTruck.SM_GPL2CateringTruck"));
    Gpl2CateringTruckMesh = Gpl2CateringTruck.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Gpl2BaggageCartTrain(
        TEXT("/Game/Goal53/GSE/SM_GPL2BaggageCartTrain.SM_GPL2BaggageCartTrain"));
    Gpl2BaggageCartTrainMesh = Gpl2BaggageCartTrain.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTractor(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTractor.SM_RampLabBaggageTractor"));
    RampLabBaggageTractorMesh = RampLabBaggageTractor.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyStaticBaggageTrain(
        TEXT("/Game/Goal53/GSE/SM_TevyStaticBaggageTrain.SM_TevyStaticBaggageTrain"));
    TevyStaticBaggageTrainMesh = TevyStaticBaggageTrain.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTractorVariant1(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTractor_Variant1.SM_RampLabBaggageTractor_Variant1"));
    RampLabBaggageTractorVariant1Mesh = RampLabBaggageTractorVariant1.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTractorVariant2(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTractor_Variant2.SM_RampLabBaggageTractor_Variant2"));
    RampLabBaggageTractorVariant2Mesh = RampLabBaggageTractorVariant2.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTractorVariant3(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTractor_Variant3.SM_RampLabBaggageTractor_Variant3"));
    RampLabBaggageTractorVariant3Mesh = RampLabBaggageTractorVariant3.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTrailer(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer.SM_RampLabBaggageTrailer"));
    RampLabBaggageTrailerMesh = RampLabBaggageTrailer.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTrailerVariant1(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant1.SM_RampLabBaggageTrailer_Variant1"));
    RampLabBaggageTrailerVariant1Mesh = RampLabBaggageTrailerVariant1.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTrailerVariant2(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant2.SM_RampLabBaggageTrailer_Variant2"));
    RampLabBaggageTrailerVariant2Mesh = RampLabBaggageTrailerVariant2.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBaggageTrailerVariant3(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant3.SM_RampLabBaggageTrailer_Variant3"));
    RampLabBaggageTrailerVariant3Mesh = RampLabBaggageTrailerVariant3.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabBeltLoader(
        TEXT("/Game/Goal53/GSE/SM_RampLabBeltLoader.SM_RampLabBeltLoader"));
    RampLabBeltLoaderMesh = RampLabBeltLoader.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabPushbackTractor(
        TEXT("/Game/Goal53/GSE/SM_RampLabPushbackTractor.SM_RampLabPushbackTractor"));
    RampLabPushbackTractorMesh = RampLabPushbackTractor.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RampLabFuelServiceTruck(
        TEXT("/Game/Goal53/GSE/SM_RampLabFuelServiceTruck.SM_RampLabFuelServiceTruck"));
    RampLabFuelServiceTruckMesh = RampLabFuelServiceTruck.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cc0BulkFuel(
        TEXT("/Game/Goal53/Environment/SM_CC0BulkFuelStore.SM_CC0BulkFuelStore"));
    Cc0BulkFuelStoreMesh = Cc0BulkFuel.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ControlTower(
        TEXT("/Game/Goal53/Environment/SM_RampLabControlTower.SM_RampLabControlTower"));
    ControlTowerMesh = ControlTower.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ApronLightMast(
        TEXT("/Game/Goal53/Environment/SM_RampLabApronLightMast.SM_RampLabApronLightMast"));
    ApronLightMastMesh = ApronLightMast.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CcByWindsock(
        TEXT("/Game/Goal53/Environment/SM_PolyforkWindsock.SM_PolyforkWindsock"));
    CcByWindsockMesh = CcByWindsock.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMaterial(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    BaseMaterial = BasicMaterial.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> SurfaceMaterial(TEXT("/Game/RampLab/Materials/M_AirportSurfacePbr.M_AirportSurfacePbr"));
    PavementMaterial = SurfaceMaterial.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> ApronConcrete(
        TEXT("/Game/Goal53/Materials/M_RampLabApronConcretePBR.M_RampLabApronConcretePBR"));
    ApronConcreteMaterial = ApronConcrete.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> AsphaltSurface(
        TEXT("/Game/RampLab/Materials/M_AirportAsphaltColorProjected.M_AirportAsphaltColorProjected"));
    AsphaltColorMaterial = AsphaltSurface.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> TerrainSurface(TEXT("/Game/RampLab/Materials/M_DemoAirportTerrainMowing.M_DemoAirportTerrainMowing"));
    DemoTerrainMaterial = TerrainSurface.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> HangarFacade(
        TEXT("/Game/RampLab/Materials/M_DemoAirportHangarFacade.M_DemoAirportHangarFacade"));
    HangarFacadeMaterial = HangarFacade.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> FboFacadeConcrete(
        TEXT("/Game/Goal53/Materials/FboFacade/M_RampLabFboFacadeConcrete.M_RampLabFboFacadeConcrete"));
    FboFacadeConcreteMaterial = FboFacadeConcrete.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> Concrete(
        TEXT("/Game/Goal53/Materials/Pavement/original-ramp-lab-concrete/T_RampLabConcreteAlbedo.T_RampLabConcreteAlbedo"));
    ConcreteTexture = Concrete.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> ApronWear(
        TEXT("/Game/Goal53/Materials/Pavement/apron-wear/T_RampLabApronWear.T_RampLabApronWear"));
    static ConstructorHelpers::FObjectFinder<UTexture2D> ApronSlabs(
        TEXT("/Game/Goal53/Materials/Pavement/apron-slabs/T_RampLabApronSlabs.T_RampLabApronSlabs"));
    ApronWearTexture = ApronSlabs.Succeeded() ? ApronSlabs.Object : ApronWear.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> ServiceWear(
        TEXT("/Game/Goal53/Materials/Pavement/service-wear/M_RampLabServiceWear.M_RampLabServiceWear"));
    ServiceWearMaterial = ServiceWear.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> AirfieldTurf(
        TEXT("/Game/Goal53/Materials/Pavement/airfield-turf/T_RampLabAirfieldTurf.T_RampLabAirfieldTurf"));
    AirfieldTurfTexture = AirfieldTurf.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> Asphalt(
        TEXT("/Game/Goal53/Materials/Pavement/asphalt_01/asphalt_01_diff_1k.asphalt_01_diff_1k"));
    AsphaltTexture = Asphalt.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> Grass(TEXT("/Game/RampLab/Textures/T_AirportGrass_Field.T_AirportGrass_Field"));
    GrassTexture = Grass.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> SparseGrassDiffuse(
        TEXT("/Game/Goal53/Materials/Pavement/sparse_grass/sparse_grass_diff_2k.sparse_grass_diff_2k"));
    SparseGrassDiffuseTexture = SparseGrassDiffuse.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> SparseGrassNormal(
        TEXT("/Game/Goal53/Materials/Pavement/sparse_grass/sparse_grass_nor_gl_2k.sparse_grass_nor_gl_2k"));
    SparseGrassNormalTexture = SparseGrassNormal.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> SparseGrassRoughness(
        TEXT("/Game/Goal53/Materials/Pavement/sparse_grass/sparse_grass_rough_2k.sparse_grass_rough_2k"));
    SparseGrassRoughnessTexture = SparseGrassRoughness.Object;
}

void ARampLabAirportEnvironment::BeginPlay()
{
    Super::BeginPlay();
    auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
    const bool bSyntheticDesign = Snapshot != nullptr && Snapshot->airport_design.has_value()
        && Snapshot->airport_design->name == "RampLab Demo Airport";
    if (bSyntheticDesign) {
        CesiumStatus = TEXT("Synthetic Demo Airport · local-meter coordinate frame · no geographic provider");
        if (Subsystem != nullptr) Subsystem->SetGeospatialStatus(CesiumStatus);
    } else {
        BuildGeographicContext();
    }
    BuildOperationalContext();

    FString ScreenshotPath;
    FString ScreenshotCameraPreset;
    double ScreenshotDelaySeconds = 35.0;
    double ScreenshotSettleSeconds = 2.0;
    FParse::Value(FCommandLine::Get(), TEXT("RampLabCameraPreset="), ScreenshotCameraPreset);
    ScreenshotCameraPreset.ReplaceInline(TEXT("\""), TEXT(""));
    ScreenshotCameraPreset.ReplaceInline(TEXT("_"), TEXT(" "));
    FParse::Value(FCommandLine::Get(), TEXT("RampLabScreenshotDelaySeconds="), ScreenshotDelaySeconds);
    if (!FMath::IsFinite(ScreenshotDelaySeconds) || ScreenshotDelaySeconds < 0.0) {
        UE_LOG(LogRampLab, Warning, TEXT("Ignoring invalid RampLabScreenshotDelaySeconds override: %.3f"), ScreenshotDelaySeconds);
        ScreenshotDelaySeconds = 35.0;
    }
    FParse::Value(FCommandLine::Get(), TEXT("RampLabScreenshotSettleSeconds="), ScreenshotSettleSeconds);
    if (!FMath::IsFinite(ScreenshotSettleSeconds) || ScreenshotSettleSeconds < 0.0) {
        UE_LOG(LogRampLab, Warning, TEXT("Ignoring invalid RampLabScreenshotSettleSeconds override: %.3f"), ScreenshotSettleSeconds);
        ScreenshotSettleSeconds = 2.0;
    }
    if (FParse::Value(FCommandLine::Get(), TEXT("RampLabScreenshot="), ScreenshotPath) && !ScreenshotPath.IsEmpty()) {
        const FString ScreenshotDirectory = FPaths::GetPath(ScreenshotPath);
        if (!ScreenshotDirectory.IsEmpty()) IFileManager::Get().MakeDirectory(*ScreenshotDirectory, true);
        FTimerHandle ScreenshotTimer;
        GetWorld()->GetTimerManager().SetTimer(ScreenshotTimer, FTimerDelegate::CreateLambda([ScreenshotPath, ScreenshotCameraPreset, ScreenshotSettleSeconds]() {
            if (auto* World = GEngine == nullptr ? nullptr : GEngine->GetCurrentPlayWorld()) {
                if (auto* GameInstance = World->GetGameInstance()) {
                    if (auto* Subsystem = GameInstance->GetSubsystem<URampLabSimulationSubsystem>()) {
                        if (!ScreenshotCameraPreset.IsEmpty()) Subsystem->SetCameraPreset(ScreenshotCameraPreset);
                    }
                }
                FTimerHandle CaptureTimer;
                World->GetTimerManager().SetTimer(CaptureTimer, FTimerDelegate::CreateLambda([ScreenshotPath]() {
                    if (auto* CaptureWorld = GEngine == nullptr ? nullptr : GEngine->GetCurrentPlayWorld()) {
                        if (auto* GameInstance = CaptureWorld->GetGameInstance()) {
                            if (auto* Subsystem = GameInstance->GetSubsystem<URampLabSimulationSubsystem>()) {
                                if (const auto* Snapshot = Subsystem->GetSnapshot()) {
                                    FString ReceiptPath;
                                    if (FParse::Value(FCommandLine::Get(), TEXT("RampLabPerformanceReceipt="), ReceiptPath)
                                        && !ReceiptPath.IsEmpty()) {
                                        const FString CaptureReceipt = FString::Printf(TEXT("%s\t%lld\n"),
                                            *Subsystem->GetCameraPreset(), Subsystem->GetPlaybackTime().count());
                                        FFileHelper::SaveStringToFile(CaptureReceipt, *(ReceiptPath + TEXT(".capture")),
                                            FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
                                    }
                                    FString AircraftStates;
                                    for (const auto& Aircraft : Snapshot->aircraft) {
                                        if (!AircraftStates.IsEmpty()) AircraftStates += TEXT(",");
                                        AircraftStates += FString::Printf(TEXT("%s:%d@G%u"),
                                            UTF8_TO_TCHAR(Aircraft.flight_number.c_str()), static_cast<int32>(Aircraft.state),
                                            Aircraft.assigned_gate.value());
                                    }
                                    FString VehicleStates;
                                    for (const auto& Vehicle : Snapshot->vehicles) {
                                        if (!VehicleStates.IsEmpty()) VehicleStates += TEXT(",");
                                        VehicleStates += FString::Printf(TEXT("%u:%d"), Vehicle.id.value(), static_cast<int32>(Vehicle.state));
                                    }
                                    UE_LOG(LogRampLab, Display,
                                        TEXT("Goal 52 screenshot state: simulation_seconds=%lld aircraft=[%s] vehicles=[%s]"),
                                        Subsystem->GetPlaybackTime().count(), *AircraftStates, *VehicleStates);
                                }
                            }
                        }
                    }
                    // The reference suite remains scene-only. Presenter HUD
                    // captures explicitly include the viewport's Slate layer.
                    const bool bShowPresenterUi = FParse::Param(FCommandLine::Get(), TEXT("RampLabPresenterHUD"));
                    FScreenshotRequest::RequestScreenshot(ScreenshotPath, bShowPresenterUi, false);
                    UE_LOG(LogRampLab, Display, TEXT("Requested Goal 52 reference screenshot: %s"), *ScreenshotPath);
                }), static_cast<float>(ScreenshotSettleSeconds), false);
            }
        }), static_cast<float>(ScreenshotDelaySeconds), false);
    }
}

void ARampLabAirportEnvironment::HandleTerrainLoaded()
{
    bCesiumConnected = true;
    CesiumStatus = TEXT("Cesium terrain connected; aerial imagery overlay configured for KAUO");
    if (auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>())
        Subsystem->SetGeospatialStatus(CesiumStatus);
    UE_LOG(LogRampLab, Display, TEXT("Cesium terrain: connected; aerial imagery: configured; georeference: KAUO"));
}

void ARampLabAirportEnvironment::BuildGeographicContext()
{
    const FRampLabAirportPlacement Placement = FRampLabAirportPlacement::Load();
    Georeference = GetWorld()->SpawnActor<ACesiumGeoreference>();
    Georeference->SetOriginLongitudeLatitudeHeight(FVector(Placement.Longitude, Placement.Latitude, Placement.HeightMeters));
    UE_LOG(LogRampLab, Display,
        TEXT("KAUO georeference: lat=%.7f lon=%.7f ellipsoid_height=%.2fm local_x_bearing=%.1fdeg offset=(%.1f, %.1f)m scale=%.2f"),
        Placement.Latitude, Placement.Longitude, Placement.HeightMeters, Placement.SimulationHeadingDegrees,
        Placement.OriginOffsetMeters.X, Placement.OriginOffsetMeters.Y, Placement.Scale);

    FCesiumTokenResolution TokenResolution = LoadCesiumToken();
    if (TokenResolution.Token.IsEmpty()) {
        CesiumStatus = TEXT("Georeferenced at KAUO; set RAMPLAB_CESIUM_ION_TOKEN for terrain and aerial imagery");
        if (auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>()) Subsystem->SetGeospatialStatus(CesiumStatus);
        UE_LOG(LogRampLab, Warning, TEXT("%s"), *CesiumStatus);
        return;
    }
    UE_LOG(LogRampLab, Display, TEXT("Cesium ion token: loaded; source: %s"), *TokenResolution.Source);

    // A transient server avoids the editor-only default-server asset creation
    // path during `-game` runs. It contains public endpoint configuration only;
    // the credential remains on the individual runtime components.
    IonServer = NewObject<UCesiumIonServer>(this, TEXT("RampLabCesiumIonServer"), RF_Transient);
    IonServer->DisplayName = TEXT("Cesium ion");
    IonServer->ServerUrl = TEXT("https://ion.cesium.com");
    IonServer->ApiUrl = TEXT("https://api.cesium.com");
    UCesiumIonServer::SetServerForNewObjects(IonServer);

    // Defer BeginPlay so Cesium never issues a transient request for its
    // default asset ID before RampLab applies the configured terrain asset.
    Terrain = GetWorld()->SpawnActorDeferred<ACesium3DTileset>(
        ACesium3DTileset::StaticClass(), FTransform::Identity);
    Terrain->SetGeoreference(Georeference);
    Terrain->SetCesiumIonServer(IonServer);
    Terrain->SetIonAssetID(Placement.TerrainAssetId);
    Terrain->SetIonAccessToken(TokenResolution.Token);
    Terrain->SetMaximumScreenSpaceError(16.0);
    Terrain->MaximumCachedBytes = 256LL * 1024LL * 1024LL;
    Terrain->ShowCreditsOnScreen = true;
    Terrain->OnTilesetLoaded.AddDynamic(this, &ARampLabAirportEnvironment::HandleTerrainLoaded);
    Terrain->FinishSpawning(FTransform::Identity);

    const ACesiumGeoreference* ResolvedGeoreference = Terrain->ResolveGeoreference();
    const FVector ResolvedOrigin = ResolvedGeoreference == nullptr
        ? FVector::ZeroVector
        : ResolvedGeoreference->GetOriginLongitudeLatitudeHeight();
    UE_LOG(LogRampLab, Display,
        TEXT("Cesium tileset georeference: resolved=%s origin=(lon=%.7f lat=%.7f height=%.2fm) explicit_binding=true"),
        ResolvedGeoreference == Georeference ? TEXT("expected") : TEXT("unexpected"),
        ResolvedOrigin.X, ResolvedOrigin.Y, ResolvedOrigin.Z);

    auto* Imagery = NewObject<URampLabIonRasterOverlay>(Terrain, TEXT("AuburnAerialImagery"));
    Imagery->IonAssetID = Placement.ImageryAssetId;
    Imagery->IonAccessToken = TokenResolution.Token;
    Imagery->CesiumIonServer = IonServer;
    Imagery->EnableOnScreenCredits();
    Terrain->AddInstanceComponent(Imagery);
    Imagery->RegisterComponent();
    Terrain->ResolveCreditSystem();

    TokenResolution.Token.Reset();
    bCesiumConnected = false;
    CesiumStatus = TEXT("Cesium token loaded; terrain and aerial imagery configured for KAUO and awaiting streamed tiles");
    if (auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>()) Subsystem->SetGeospatialStatus(CesiumStatus);
    UE_LOG(LogRampLab, Display, TEXT("%s (credits visible)"), *CesiumStatus);
}

void ARampLabAirportEnvironment::BuildOperationalContext()
{
    // The basic-shape material is lit in linear space. Keep the base values
    // deliberately restrained so automatic exposure does not wash the overlay
    // out against darker aerial imagery.
    auto CreatePavementMaterial = [this](UTexture2D* Texture, FLinearColor Tint,
        FLinearColor FallbackColor, float Roughness, float Brightness) -> UMaterialInstanceDynamic* {
        const bool bUsesWorldProjectedColor = Texture == AsphaltTexture
            && AsphaltColorMaterial != nullptr;
        UMaterialInterface* ParentMaterial = Texture == ConcreteTexture && ApronConcreteMaterial != nullptr
            ? ApronConcreteMaterial.Get()
            : (bUsesWorldProjectedColor ? AsphaltColorMaterial.Get() : PavementMaterial.Get());
        if (ParentMaterial == nullptr || Texture == nullptr) return CreateMaterial(FallbackColor);
        auto* Material = UMaterialInstanceDynamic::Create(ParentMaterial, this);
        Material->SetTextureParameterValue(TEXT("SurfaceTexture"), Texture);
        Material->SetVectorParameterValue(TEXT("ColorTint"), Tint);
        Material->SetScalarParameterValue(TEXT("SurfaceRoughness"), Roughness);
        Material->SetScalarParameterValue(TEXT("SurfaceBrightness"), Brightness);
        if (bUsesWorldProjectedColor) {
            Material->SetVectorParameterValue(TEXT("SurfaceFlatColor"), FallbackColor);
            Material->SetScalarParameterValue(TEXT("SurfaceTextureStrength"), 0.28f);
        } else if (Texture == ConcreteTexture) {
            Material->SetVectorParameterValue(TEXT("SurfaceFlatColor"), FallbackColor);
            // Albedo now uses an independent 102.4 m world-projected UV scale,
            // while normal and roughness retain their 8.33 m detail repeat.
            // Keep enough albedo response for realistic concrete without
            // reintroducing the former 2 m normal-map repeat in the apron.
            Material->SetScalarParameterValue(TEXT("SurfaceAlbedoWorldUvPerCentimeter"), 1.0f / 102400.0f);
            Material->SetScalarParameterValue(TEXT("SurfaceTextureStrength"), 0.42f);
            Material->SetScalarParameterValue(TEXT("SurfaceNormalStrength"), 0.12f);
            Material->SetScalarParameterValue(TEXT("SurfaceRoughnessTextureStrength"), 0.12f);
            Material->SetScalarParameterValue(TEXT("ApronMacroColorAmplitude"), 1.10f);
            UE_LOG(LogRampLab, Display,
                TEXT("GOAL53_APRON_PBR_PARAMETERS albedo=0.42 albedo_repeat_m=102.4 normal=0.12 roughness=0.12 micro_repeat_m=8.333 macro=1.10 geometry_unchanged=true"));
        }
        // Pavement color uses world projection so large footprints retain the
        // texture's physical scale; tangent-space normal maps do not match these UVs.
        // The synthetic concrete's tangent normal and roughness maps retain
        // their authored 8.33 m physical scale. Concrete albedo is projected
        // independently at 102.4 m to avoid repeating the full color pattern.
        // Keep the concrete normal/roughness frequencies at their authored
        // 8.33 m physical scale. A later generic 2.08 m projection override
        // made the normal-map repeat resolve as a visible square lattice in
        // the packaged apron views, despite the independent broad albedo UV.
        const float WorldProjectionScale = Texture == ConcreteTexture ? 0.0012f : 0.0048f;
        Material->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), WorldProjectionScale);
        return Material;
    };
    auto* RunwayMaterial = CreatePavementMaterial(AsphaltTexture, FLinearColor(0.96f, 1.02f, 1.10f),
        FLinearColor(0.055f, 0.063f, 0.071f), 0.92f, 1.0f);
    auto* Taxiway = CreatePavementMaterial(AsphaltTexture, FLinearColor(1.72f, 1.82f, 1.66f),
        FLinearColor(0.095f, 0.105f, 0.091f), 0.90f, 1.0f);
    // The synthetic apron uses a complete project-authored seamless concrete
    // albedo, normal, and roughness set with independent macro variation.
    auto* Apron = CreatePavementMaterial(ConcreteTexture, FLinearColor(0.62f, 0.63f, 0.64f),
        FLinearColor(0.22f, 0.23f, 0.24f), 0.94f, 0.84f);
    if (Apron != nullptr && ConcreteTexture != nullptr) {
        // The slab atlas repeats a high-contrast 8 m square grid across the
        // entire apron. Use the seamless concrete aggregate here and retain
        // independent macro wear and the localized service stains below.
        Apron->SetTextureParameterValue(TEXT("SurfaceTexture"), ConcreteTexture);
        Apron->SetScalarParameterValue(TEXT("SurfaceAlbedoWorldUvPerCentimeter"), 1.0f / 12800.0f);
    }
    const FLinearColor TerrainFlatColors[] = {
        FLinearColor(0.095f, 0.135f, 0.043f), FLinearColor(0.101f, 0.139f, 0.046f),
        FLinearColor(0.107f, 0.144f, 0.049f), FLinearColor(0.114f, 0.149f, 0.053f),
        FLinearColor(0.121f, 0.155f, 0.058f), FLinearColor(0.128f, 0.161f, 0.063f),
        FLinearColor(0.121f, 0.154f, 0.057f), FLinearColor(0.111f, 0.146f, 0.05f),
    };
    auto* Turf = DemoTerrainMaterial != nullptr
        ? UMaterialInstanceDynamic::Create(DemoTerrainMaterial, this)
        : CreatePavementMaterial(GrassTexture, FLinearColor(0.84f, 0.86f, 0.72f),
            FLinearColor(0.105f, 0.19f, 0.095f), 0.98f, 1.0f);
    if (Turf != nullptr) {
        if (DemoTerrainMaterial != nullptr) {
            Turf->SetVectorParameterValue(TEXT("FieldColorLow"), TerrainFlatColors[0] * 0.42f);
            Turf->SetVectorParameterValue(TEXT("FieldColorHigh"), TerrainFlatColors[0] * 1.30f);
            Turf->SetTextureParameterValue(TEXT("FieldTexture"), GrassTexture != nullptr
                ? GrassTexture : SparseGrassDiffuseTexture);
            Turf->SetVectorParameterValue(TEXT("FieldTextureTint"), FLinearColor(0.94f, 1.00f, 0.86f));
            Turf->SetScalarParameterValue(TEXT("FieldDetailStrength"), 0.34f);
            Turf->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), 0.0005f);
            if (SparseGrassNormalTexture != nullptr) {
                Turf->SetTextureParameterValue(TEXT("SparseGrassNormal"), SparseGrassNormalTexture);
            }
            if (SparseGrassRoughnessTexture != nullptr) {
                Turf->SetTextureParameterValue(TEXT("SparseGrassRoughness"), SparseGrassRoughnessTexture);
            }
        } else {
            Turf->SetScalarParameterValue(TEXT("SurfaceTextureStrength"), 0.65f);
            Turf->SetVectorParameterValue(TEXT("SurfaceFlatColor"), FLinearColor(0.095f, 0.135f, 0.043f));
            Turf->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), 0.00018f);
        }
    }
    UMaterialInstanceDynamic* TerrainBandMaterials[UE_ARRAY_COUNT(TerrainFlatColors)]{};
    TerrainBandMaterials[0] = Turf;
    for (int32 Band = 1; Band < UE_ARRAY_COUNT(TerrainBandMaterials); ++Band) {
        auto* BandMaterial = DemoTerrainMaterial != nullptr
            ? UMaterialInstanceDynamic::Create(DemoTerrainMaterial, this)
            : CreatePavementMaterial(GrassTexture, FLinearColor(0.84f, 0.86f, 0.72f),
                TerrainFlatColors[Band], 0.98f, 1.0f);
        if (BandMaterial != nullptr) {
            if (DemoTerrainMaterial != nullptr) {
                const FLinearColor Color = TerrainFlatColors[Band];
                BandMaterial->SetVectorParameterValue(TEXT("FieldColorLow"), Color * 0.42f);
                BandMaterial->SetVectorParameterValue(TEXT("FieldColorHigh"), Color * 1.30f);
                BandMaterial->SetTextureParameterValue(TEXT("FieldTexture"), GrassTexture != nullptr
                    ? GrassTexture : SparseGrassDiffuseTexture);
                BandMaterial->SetVectorParameterValue(TEXT("FieldTextureTint"), FLinearColor(0.94f, 1.00f, 0.86f));
                BandMaterial->SetScalarParameterValue(TEXT("FieldDetailStrength"), 0.34f);
                BandMaterial->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), 0.0005f);
                if (SparseGrassNormalTexture != nullptr) {
                    BandMaterial->SetTextureParameterValue(TEXT("SparseGrassNormal"), SparseGrassNormalTexture);
                }
                if (SparseGrassRoughnessTexture != nullptr) {
                    BandMaterial->SetTextureParameterValue(TEXT("SparseGrassRoughness"), SparseGrassRoughnessTexture);
                }
            } else {
                BandMaterial->SetScalarParameterValue(TEXT("SurfaceTextureStrength"), 0.65f);
                BandMaterial->SetVectorParameterValue(TEXT("SurfaceFlatColor"), TerrainFlatColors[Band]);
                BandMaterial->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), 0.00018f);
            }
        }
        TerrainBandMaterials[Band] = BandMaterial;
    }
    // Landscape-scale mowing and moisture variation remains legible from
    // overview distances. The existing PBR normal and roughness inputs retain
    // their authored close-range treatment.
    if (DemoTerrainMaterial != nullptr && AirfieldTurfTexture != nullptr) {
        for (auto* BandMaterial : TerrainBandMaterials) {
            if (BandMaterial == nullptr) continue;
            BandMaterial->SetTextureParameterValue(TEXT("FieldTexture"), AirfieldTurfTexture);
            BandMaterial->SetVectorParameterValue(TEXT("FieldTextureTint"), FLinearColor::White);
            BandMaterial->SetScalarParameterValue(TEXT("FieldDetailStrength"), 0.68f);
            BandMaterial->SetScalarParameterValue(TEXT("WorldUvPerCentimeter"), 1.0f / 96000.0f);
        }
    }
    auto* Marking = CreateMaterial(FLinearColor(0.84f, 0.84f, 0.78f));
    auto* TaxiMarking = CreateMaterial(FLinearColor(0.92f, 0.62f, 0.08f));
    auto* StandSafetyPaint = CreateMaterial(FLinearColor(0.46f, 0.065f, 0.035f));
    auto* StandNumberBacking = CreateMaterial(FLinearColor(0.055f, 0.060f, 0.055f));
    auto* Building = CreateMaterial(FLinearColor(0.32f, 0.35f, 0.36f));
    auto* BuildingRoof = CreateMaterial(FLinearColor(0.19f, 0.22f, 0.23f));
    auto* HangarFacade = HangarFacadeMaterial != nullptr
        ? UMaterialInstanceDynamic::Create(HangarFacadeMaterial, this) : Building;

    if (const auto* GameInstance = GetWorld()->GetGameInstance()) {
        if (const auto* Subsystem = GameInstance->GetSubsystem<URampLabSimulationSubsystem>()) {
            if (const auto* Snapshot = Subsystem->GetSnapshot(); Snapshot != nullptr
                && Snapshot->airport_design.has_value() && Snapshot->airport_design->name == "RampLab Demo Airport") {
                const auto& Design = *Snapshot->airport_design;
                if (Apron != nullptr && ApronConcreteMaterial != nullptr) {
                    DemoApronMacroColor = CreateDemoApronMacroColor();
                    if (DemoApronMacroColor != nullptr) {
                        Apron->SetTextureParameterValue(TEXT("ApronMacroVariation"), DemoApronMacroColor);
                    }
                    Apron->SetScalarParameterValue(TEXT("ApronMacroWorldUvPerCentimeter"), 1.0f / 102400.0f);
                    Apron->SetScalarParameterValue(TEXT("SurfaceTextureStrength"), 0.0f);
                    Apron->SetScalarParameterValue(TEXT("SurfaceNormalStrength"), 0.0f);
                    Apron->SetScalarParameterValue(TEXT("SurfaceRoughnessTextureStrength"), 0.01f);
                    Apron->SetScalarParameterValue(TEXT("ApronMacroColorAmplitude"), 0.45f);
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_APRON_MACRO tile_m=1024 amplitude=0.45 linear_uncompressed=true"));
                }
                if (DemoTerrainMaterial != nullptr) {
                    DemoFieldColor = CreateDemoFieldColor();
                    if (DemoFieldColor != nullptr) {
                        for (auto* BandMaterial : TerrainBandMaterials)
                            if (BandMaterial != nullptr)
                            {
                                BandMaterial->SetTextureParameterValue(TEXT("FieldTexture"), DemoFieldColor);
                                BandMaterial->SetScalarParameterValue(TEXT("MowContrast"), 0.0f);
                                BandMaterial->SetScalarParameterValue(TEXT("FieldDetailStrength"), 0.90f);
                            }
                        UE_LOG(LogRampLab, Display,
                            TEXT("Synthetic field color: seeded periodic moisture and growth variation; visual only"));
                    }
                }
                const auto ToLocal = [](airside::Point2d Point, double Z = 0.0) {
                    return FVector(Point.x_m * 100.0, -Point.y_m * 100.0, Z);
                };
                const double OperationalLayerOffsetCm = FRampLabAirportPlacement::Load().OperationalLayerHeightCm;
                TMap<UMaterialInstanceDynamic*, UInstancedStaticMeshComponent*> AirportSegmentBatches;
                int32 AirportSegmentInstanceCount = 0;
                auto AddLocalSegment = [this, &ToLocal, OperationalLayerOffsetCm, Marking, TaxiMarking,
                    StandSafetyPaint, &AirportSegmentBatches,
                    &AirportSegmentInstanceCount](const FString& Name, airside::Point2d A, airside::Point2d B,
                    double WidthMeters, UMaterialInstanceDynamic* Material, double HeightCm = 24.0,
                    double ThicknessScale = 0.12) {
                    const FVector Start = ToLocal(A, HeightCm), End = ToLocal(B, HeightCm);
                    const FVector Delta = End - Start;
                    if (Delta.Size2D() < 1.0 || WidthMeters <= 0.0 || Material == nullptr) {
                        UE_LOG(LogRampLab, Warning, TEXT("Skipping invalid simulator-derived airport segment '%s'"), *Name);
                        return;
                    }
                    auto** Batch = AirportSegmentBatches.Find(Material);
                    if (Batch == nullptr) {
                        const FName BatchName(*FString::Printf(TEXT("DemoAirportSegmentBatch_%d"), AirportSegmentBatches.Num()));
                        auto* NewBatch = NewObject<UInstancedStaticMeshComponent>(this, BatchName);
                        NewBatch->SetupAttachment(SceneRoot);
                        NewBatch->SetStaticMesh(CubeMesh);
                        NewBatch->SetMobility(EComponentMobility::Static);
                        NewBatch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        // Painted lines and flush road patches do not need to cast shadows.
                        NewBatch->SetCastShadow(false);
                        NewBatch->SetMaterial(0, Material);
                        NewBatch->RegisterComponent();
                        StaticGeometry.Add(NewBatch);
                        Batch = &AirportSegmentBatches.Add(Material, NewBatch);
                    }
                    const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X));
                    FVector Center = (Start + End) * 0.5f + FVector(0.0, 0.0, OperationalLayerOffsetCm);
                    if (Material == Marking || Material == TaxiMarking || Material == StandSafetyPaint) {
                        // Paint is a thin surface layer above the 8 cm operational
                        // pavement, 16 cm support pads, and road strips. Raised cubes read as
                        // rails in low-angle aircraft views.
                        Center.Z = OperationalLayerOffsetCm + 18.5;
                        ThicknessScale = 0.002;
                    }
                    (*Batch)->AddInstance(FTransform(FRotator(0.0f, Yaw, 0.0f), Center,
                        FVector(Delta.Size2D() / 100.0, WidthMeters, ThicknessScale)));
                    ++AirportSegmentInstanceCount;
                };
                auto AddFootprint = [this](const FString& Name, const std::vector<airside::Point2d>& Points,
                    UMaterialInstanceDynamic* Material, double ZCm = 12.0) -> FVector2D {
                    if (Points.size() < 3 || Material == nullptr) return FVector2D::ZeroVector;
                    double MinX = Points.front().x_m, MaxX = MinX, MinY = Points.front().y_m, MaxY = MinY;
                    TArray<FVector2D> Polygon;
                    Polygon.Reserve(static_cast<int32>(Points.size()));
                    for (const auto& Point : Points) {
                        MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m);
                        MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m);
                        Polygon.Emplace(Point.x_m * 100.0, -Point.y_m * 100.0);
                    }
                    const FVector2D Center((MinX + MaxX) * 0.5, (MinY + MaxY) * 0.5);
                    TArray<FVector2D> WoundPolygon;
                    FGeomTools2D::CorrectPolygonWinding(WoundPolygon, Polygon, false);
                    TArray<FVector2D> Triangulated;
                    const bool bTriangulated = FGeomTools2D::TriangulatePoly(Triangulated, WoundPolygon);
                    if (!bTriangulated || Triangulated.Num() < 3 || Triangulated.Num() % 3 != 0) {
                        UE_LOG(LogRampLab, Warning, TEXT("Footprint triangulation failed: %s vertices=%d"), *Name, WoundPolygon.Num());
                        return Center;
                    }
                    const double SurfaceZ = ZCm + FRampLabAirportPlacement::Load().OperationalLayerHeightCm;
                    TArray<FVector> Vertices;
                    TArray<int32> Triangles;
                    TArray<FVector> Normals;
                    TArray<FVector2D> UVs;
                    TArray<FLinearColor> Colors;
                    for (const FVector2D& Point : Triangulated) {
                        const int32 VertexIndex = Vertices.Num();
                        Vertices.Emplace(Point.X, Point.Y, SurfaceZ);
                        Triangles.Add(VertexIndex);
                        Normals.Emplace(0.0, 0.0, 1.0);
                        UVs.Emplace(Point.X * 0.0048, Point.Y * 0.0048);
                        Colors.Emplace(FLinearColor::White);
                    }
                    for (int32 TriangleIndex = 0; TriangleIndex < Triangles.Num(); TriangleIndex += 3) {
                        Swap(Triangles[TriangleIndex + 1], Triangles[TriangleIndex + 2]);
                    }
                    auto* Surface = NewObject<UProceduralMeshComponent>(this, *FString::Printf(TEXT("%s_Polygon"), *Name));
                    Surface->SetupAttachment(SceneRoot);
                    Surface->SetMobility(EComponentMobility::Static);
                    Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Surface->SetCastShadow(false);
                    Surface->CreateMeshSection_LinearColor(0, Vertices, Triangles, Normals, UVs, Colors, {}, false);
                    Surface->SetMaterial(0, Material);
                    Surface->RegisterComponent();
                    StaticGeometry.Add(Surface);
                    return FVector2D((MinX + MaxX) * 0.5, (MinY + MaxY) * 0.5);
                };

                if (DemoAirportTerrainMesh != nullptr) {
                    const auto Placement = FRampLabAirportPlacement::Load();
                    auto* TerrainGround = NewObject<UStaticMeshComponent>(this, TEXT("DemoAirportRollingTerrain"));
                    TerrainGround->SetupAttachment(SceneRoot);
                    TerrainGround->SetStaticMesh(DemoAirportTerrainMesh);
                    TerrainGround->SetMobility(EComponentMobility::Static);
                    TerrainGround->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    TerrainGround->SetCastShadow(false);
                    // Keep the terrain only 7 cm below the airport's nominal
                    // grade. The previous 115 cm drop made the grass field a
                    // visible step below apron, taxiway and parked scenery.
                    TerrainGround->SetWorldLocation(FVector(0.0, 0.0, Placement.OperationalLayerHeightCm - 7.0));
                    TerrainGround->SetWorldScale3D(FVector::OneVector);
                    for (int32 Slot = 0; Slot < DemoAirportTerrainMesh->GetStaticMaterials().Num(); ++Slot) {
                        TerrainGround->SetMaterial(Slot, TerrainBandMaterials[FMath::Clamp(
                            Slot, 0, UE_ARRAY_COUNT(TerrainBandMaterials) - 1)]);
                    }
                    TerrainGround->RegisterComponent();
                    StaticGeometry.Add(TerrainGround);

                    // A continuous, non-colliding landscape layer adds low
                    // rural ridges beyond the operational airport. It starts
                    // below the original ground and fades below it at every
                    // outer edge, leaving all airport surfaces on grade.
                    auto* Landscape = NewObject<UProceduralMeshComponent>(
                        this, TEXT("DemoVisualOnlyRuralRelief"));
                    Landscape->SetupAttachment(SceneRoot);
                    Landscape->SetMobility(EComponentMobility::Static);
                    Landscape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Landscape->SetCastShadow(false);
                    TArray<FVector> Vertices, Normals;
                    TArray<FVector2D> Uvs;
                    TArray<FColor> Colors;
                    TArray<FProcMeshTangent> Tangents;
                    TArray<int32> Triangles;
                    constexpr int32 GridSide = 201;
                    constexpr double StepMeters = 100.0;
                    auto Height = [](double X, double Y) {
                        return DemoAirportTerrainHeightMeters(X, Y);
                    };
                    for (int32 Row = 0; Row < GridSide; ++Row) {
                        for (int32 Column = 0; Column < GridSide; ++Column) {
                            const double X = (Column - 100) * StepMeters;
                            const double Y = (Row - 100) * StepMeters;
                            const double Z = Height(X, Y);
                            const double Dx = (Height(X + 5.0, Y) - Height(X - 5.0, Y)) / 10.0;
                            const double Dy = (Height(X, Y + 5.0) - Height(X, Y - 5.0)) / 10.0;
                            Vertices.Add(FVector(X * 100.0, -Y * 100.0, Z * 100.0));
                            Normals.Add(FVector(-Dx, Dy, 1.0).GetSafeNormal());
                            Uvs.Add(FVector2D(X / 100.0, Y / 100.0));
                            Colors.Add(FColor::White);
                            Tangents.Add(FProcMeshTangent(FVector(1.0, 0.0, Dx).GetSafeNormal(), false));
                        }
                    }
                    for (int32 Row = 0; Row < GridSide - 1; ++Row) {
                        for (int32 Column = 0; Column < GridSide - 1; ++Column) {
                            const int32 A = Row * GridSide + Column;
                            const int32 B = A + 1, C = A + GridSide, D = C + 1;
                            Triangles.Append({A, C, B, B, C, D, B, C, A, D, C, B});
                        }
                    }
                    Landscape->CreateMeshSection(0, Vertices, Triangles, Normals, Uvs, Colors, Tangents, false);
                    // The static terrain lies 7 cm below grade. Keep this
                    // continuous visual relief just above it so the field
                    // material remains visible across the flat airfield too.
                    UMaterialInterface* LandscapeMaterial = Turf;
                    if (DemoTerrainMaterial != nullptr && DemoFieldColor != nullptr) {
                        auto* Field = UMaterialInstanceDynamic::Create(DemoTerrainMaterial, this);
                        Field->SetVectorParameterValue(TEXT("FieldColorLow"), TerrainFlatColors[0] * 0.42f);
                        Field->SetVectorParameterValue(TEXT("FieldColorHigh"), TerrainFlatColors[0] * 1.30f);
                        Field->SetTextureParameterValue(TEXT("FieldTexture"), DemoFieldColor);
                        Field->SetVectorParameterValue(TEXT("FieldTextureTint"), FLinearColor::White);
                        Field->SetScalarParameterValue(TEXT("FieldDetailStrength"), 0.25f);
                        Field->SetScalarParameterValue(TEXT("MowContrast"), 0.04f);
                        LandscapeMaterial = Field;
                    }
                    Landscape->SetMaterial(0, LandscapeMaterial);
                    Landscape->SetWorldLocation(FVector(0.0, 0.0, Placement.OperationalLayerHeightCm - 1.0));
                    Landscape->RegisterComponent();
                    StaticGeometry.Add(Landscape);
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_RURAL_RELIEF vertices=%d triangles=%d airport_grade_unchanged=true collision=false"),
                        Vertices.Num(), Triangles.Num() / 3);
                } else {
                    AddBox(TEXT("DemoAirport_Turf"), FVector(0, 0, -115), FVector(5000, 4000, 2), 0, Turf);
                }
                auto* ShoulderMaterial = CreateMaterial(FLinearColor(0.105f, 0.112f, 0.116f));
                for (const auto& Runway : Design.runways) {
                    const FVector A = ToLocal(Runway.threshold_09), B = ToLocal(Runway.threshold_27);
                    const FVector Delta = B - A;
                    // The shoulder top must stay below the runway's 8 cm
                    // surface. A centered 36 cm box otherwise covers the
                    // asphalt and leaves paint nearly coplanar with it.
                    AddBox(FString(TEXT("DemoRunwayShoulders_")) + UTF8_TO_TCHAR(Runway.id.c_str()),
                        (A + B) * 0.5f + FVector(0.0, 0.0, -20.0),
                        FVector(Delta.Size2D() / 100.0, Runway.width_m + 12.0, 0.36),
                        FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X)), ShoulderMaterial, false);
                }
                const auto ApronRegion = std::ranges::find_if(Design.regions,
                    [](const airside::AirportSurfaceRegion& Region) {
                        return Region.id == "APRON" && Region.kind == "apron";
                    });
                if (ApronLightMastMesh != nullptr && ApronRegion != Design.regions.end()
                    && ApronRegion->footprint.size() >= 4) {
                    double MinX = ApronRegion->footprint.front().x_m;
                    double MaxX = MinX;
                    double MinY = ApronRegion->footprint.front().y_m;
                    double MaxY = MinY;
                    for (const auto& Point : ApronRegion->footprint) {
                        MinX = FMath::Min(MinX, Point.x_m);
                        MaxX = FMath::Max(MaxX, Point.x_m);
                        MinY = FMath::Min(MinY, Point.y_m);
                        MaxY = FMath::Max(MaxY, Point.y_m);
                    }
                    const double InsetX = FMath::Min(35.0, (MaxX - MinX) * 0.08);
                    const double InsetY = FMath::Min(12.0, (MaxY - MinY) * 0.1);
                    const double MastGroundZ = -ApronLightMastMesh->GetBoundingBox().Min.Z + 2.0;
                    // Keep the four apron floodlights on the perimeter while
                    // shifting the two west-edge masts east. Their former
                    // corners sat directly in the A1 service sightline.
                    const airside::Point2d MastPositions[] = {
                        {MinX + InsetX + 100.0, MinY + InsetY},
                        {MinX + InsetX + 140.0, MaxY - InsetY},
                        {MaxX - InsetX, MinY + InsetY},
                        {MaxX - InsetX, MaxY - InsetY},
                    };
                    int32 MastIndex = 0;
                    for (const auto& Position : MastPositions) {
                        AddStaticAsset(FString::Printf(TEXT("DemoRampLabApronLightMast_%02d"), MastIndex++),
                            ApronLightMastMesh, ToLocal(Position, MastGroundZ), FVector::OneVector);
                    }
                    // Intermediate floodlight towers on the terminal-side apron
                    // edge. Use the gaps between authored stands and keep clear
                    // of every graph road, including service spurs. These are
                    // visual fixtures and carry no simulator identity.
                    TArray<double> StandCenters;
                    for (const auto& Stand : Design.stands) {
                        if (Stand.footprint.empty()) continue;
                        double X = 0.0;
                        for (const auto& Point : Stand.footprint) X += Point.x_m;
                        StandCenters.Add(X / static_cast<double>(Stand.footprint.size()));
                    }
                    StandCenters.Sort();
                    for (int32 I = 1; I < StandCenters.Num(); ++I) {
                        const airside::Point2d Position{
                            (StandCenters[I - 1] + StandCenters[I]) * 0.5, MaxY - 2.0};
                        if (Position.x_m <= MinX + InsetX + 10.0
                            || Position.x_m >= MaxX - InsetX - 10.0) continue;
                        bool bClear = true;
                        for (const auto& Existing : MastPositions) {
                            const double DX = Position.x_m - Existing.x_m;
                            const double DY = Position.y_m - Existing.y_m;
                            if (DX * DX + DY * DY < 70.0 * 70.0) bClear = false;
                        }
                        for (const auto& Road : Snapshot->roads) {
                            for (std::size_t S = 1; S < Road.centerline.size(); ++S) {
                                const auto A = Road.centerline[S - 1], B = Road.centerline[S];
                                const double DX = B.x_m - A.x_m, DY = B.y_m - A.y_m;
                                const double LengthSquared = DX * DX + DY * DY;
                                const double T = LengthSquared > 0.01 ? FMath::Clamp(
                                    ((Position.x_m - A.x_m) * DX + (Position.y_m - A.y_m) * DY)
                                        / LengthSquared, 0.0, 1.0) : 0.0;
                                const double DistanceSquared = FMath::Square(Position.x_m - A.x_m - T * DX)
                                    + FMath::Square(Position.y_m - A.y_m - T * DY);
                                if (DistanceSquared < FMath::Square(Road.width_m * 0.5 + 8.0)) bClear = false;
                            }
                        }
                        if (!bClear) continue;
                        AddStaticAsset(FString::Printf(TEXT("DemoRampLabApronLightMast_%02d"), MastIndex++),
                            ApronLightMastMesh, ToLocal(Position, MastGroundZ), FVector::OneVector);
                    }
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_APRON_LIGHT_MASTS count=%d apron_bounds_m=(%.1f,%.1f)-(%.1f,%.1f) west_edge_shifts_m=100,140 collision=false"),
                        MastIndex, MinX, MinY, MaxX, MaxY);
                }

                for (const auto& Region : Design.regions) {
                    UMaterialInstanceDynamic* Surface = Region.kind == "runway" ? RunwayMaterial
                        : Region.kind == "apron" ? Apron
                        : Region.kind == "service_road" ? CreateMaterial(FLinearColor(0.085f, 0.095f, 0.095f)) : Taxiway;
                    AddFootprint(FString(TEXT("DemoSurface_")) + UTF8_TO_TCHAR(Region.id.c_str()), Region.footprint, Surface, 8.0);
                }

                // The apron has an asphalt maneuvering area and concrete
                // stand pads. Keep the finish inside the rectangular authored
                // apron and derive the transition from the stand footprints.
                // This is a visual surface treatment only.
                if (ApronRegion != Design.regions.end() && ApronRegion->footprint.size() == 4
                    && !Design.stands.empty()) {
                    double MinX = ApronRegion->footprint.front().x_m, MaxX = MinX;
                    double MinY = ApronRegion->footprint.front().y_m, MaxY = MinY;
                    for (const auto& Point : ApronRegion->footprint) {
                        MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m);
                        MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m);
                    }
                    bool bRectangular = true;
                    for (const auto& Point : ApronRegion->footprint)
                        bRectangular &= (FMath::IsNearlyEqual(Point.x_m, MinX) || FMath::IsNearlyEqual(Point.x_m, MaxX))
                            && (FMath::IsNearlyEqual(Point.y_m, MinY) || FMath::IsNearlyEqual(Point.y_m, MaxY));
                    double StandFront = MaxY;
                    for (const auto& Stand : Design.stands)
                        for (const auto& Point : Stand.footprint) StandFront = FMath::Min(StandFront, Point.y_m);
                    const double Transition = StandFront - 12.0;
                    if (bRectangular && MaxX > MinX && Transition > MinY && Transition < MaxY) {
                        auto* ManeuverAsphalt = CreatePavementMaterial(AsphaltTexture,
                            FLinearColor(1.45f, 1.48f, 1.46f), FLinearColor(0.09f, 0.10f, 0.10f), 0.92f, 1.0f);
                        const std::vector<airside::Point2d> ManeuverFootprint = {
                            {MinX, MinY}, {MaxX, MinY}, {MaxX, Transition}, {MinX, Transition}
                        };
                        AddFootprint(TEXT("DemoApronManeuverAsphalt"), ManeuverFootprint, ManeuverAsphalt, 8.7);
                        UE_LOG(LogRampLab, Display,
                            TEXT("GOAL53_APRON_FINISH asphalt_transition_y=%.1f collision=false simulator_design_unchanged=true"),
                            Transition);
                    }
                }

                // Flush stormwater inlets along the terminal-side apron edge.
                // These collisionless, batched visual details do not define
                // routes or change the simulator's airport geometry.
                if (ApronRegion != Design.regions.end() && ApronRegion->footprint.size() == 4) {
                    double MinX = ApronRegion->footprint.front().x_m, MaxX = MinX;
                    double MaxY = ApronRegion->footprint.front().y_m;
                    for (const auto& Point : ApronRegion->footprint) {
                        MinX = FMath::Min(MinX, Point.x_m);
                        MaxX = FMath::Max(MaxX, Point.x_m);
                        MaxY = FMath::Max(MaxY, Point.y_m);
                    }
                    auto* Inlet = CreateMaterial(FLinearColor(0.035f, 0.041f, 0.042f));
                    auto* Iron = CreateMaterial(FLinearColor(0.19f, 0.21f, 0.20f));
                    for (double X = MinX + 12.0; X < MaxX - 12.0; X += 24.0) {
                        const double Y = MaxY - 1.2;
                        AddBox(TEXT("DemoApronDrainRecess"), ToLocal({X, Y}, 9.2),
                            FVector(1.8, 0.55, 0.018), 0.0f, Inlet, false);
                        for (const double Side : {-0.25, 0.25}) {
                            AddBox(TEXT("DemoApronDrainFrame"), ToLocal({X, Y + Side}, 10.4),
                                FVector(1.8, 0.045, 0.018), 0.0f, Iron, false);
                        }
                        for (int32 Bar = 0; Bar < 9; ++Bar) {
                            AddBox(TEXT("DemoApronDrainGrate"), ToLocal({X - 0.8 + Bar * 0.2, Y}, 10.4),
                                FVector(0.045, 0.48, 0.018), 0.0f, Iron, false);
                        }
                    }
                }

                // Sparse sealed construction joints give the synthetic apron a
                // readable physical scale. They are visual-only and sit below
                // the painted markings and service wear. The rectangular bounds
                // check keeps these strips within the authored apron footprint.
                if (ApronRegion != Design.regions.end() && ApronRegion->footprint.size() == 4) {
                    double MinX = ApronRegion->footprint.front().x_m, MaxX = MinX;
                    double MinY = ApronRegion->footprint.front().y_m, MaxY = MinY;
                    for (const auto& Point : ApronRegion->footprint) {
                        MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m);
                        MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m);
                    }
                    bool bRectangle = MaxX - MinX > 20.0 && MaxY - MinY > 20.0;
                    for (const auto& Point : ApronRegion->footprint) {
                        bRectangle &= (FMath::IsNearlyEqual(Point.x_m, MinX) || FMath::IsNearlyEqual(Point.x_m, MaxX))
                            && (FMath::IsNearlyEqual(Point.y_m, MinY) || FMath::IsNearlyEqual(Point.y_m, MaxY));
                    }
                    if (bRectangle) {
                        TArray<FVector> Vertices, Normals;
                        TArray<int32> Triangles;
                        TArray<FVector2D> UVs;
                        const double Z = OperationalLayerOffsetCm + 9.0;
                        const auto AddJoint = [&](double X0, double Y0, double X1, double Y1, double Width) {
                            const double Length = FMath::Sqrt(FMath::Square(X1 - X0) + FMath::Square(Y1 - Y0));
                            if (Length < 0.01) return;
                            const double DX = -(Y1 - Y0) * Width * 0.5 / Length;
                            const double DY = (X1 - X0) * Width * 0.5 / Length;
                            const int32 First = Vertices.Num();
                            Vertices.Add(ToLocal({X0 + DX, Y0 + DY}, Z));
                            Vertices.Add(ToLocal({X1 + DX, Y1 + DY}, Z));
                            Vertices.Add(ToLocal({X1 - DX, Y1 - DY}, Z));
                            Vertices.Add(ToLocal({X0 - DX, Y0 - DY}, Z));
                            for (int32 Vertex = 0; Vertex < 4; ++Vertex) {
                                Normals.Add(FVector::UpVector);
                                UVs.Add(FVector2D::ZeroVector);
                            }
                            for (const int32 Index : {0, 2, 1, 0, 3, 2}) Triangles.Add(First + Index);
                        };
                        // Keep the continuous macro surface visible. Opaque replacement
                        // rectangles made isolated pours look like oversized patches
                        // in the packaged apron and live aircraft views. Service
                        // wear is rendered separately at the authored stands.
                        FRandomStream JointRandom(53057);
                        // Construction pours are staggered across strips. Fine
                        // saw-cut grids are intentionally omitted at this distance.
                        double PreviousY = MinY + 0.1;
                        while (PreviousY < MaxY - 0.2) {
                            const double NextY = FMath::Min(MaxY - 0.1,
                                PreviousY + static_cast<double>(JointRandom.FRandRange(19.0f, 25.0f)));
                            for (double X = MinX + JointRandom.FRandRange(4.0f, 18.0f);
                                 X < MaxX - 0.2; X += JointRandom.FRandRange(15.0f, 22.0f)) {
                                AddJoint(X, PreviousY, X, NextY, JointRandom.FRandRange(0.035f, 0.055f));
                            }
                            if (NextY < MaxY - 0.2)
                                AddJoint(MinX + 0.1, NextY, MaxX - 0.1, NextY, 0.05);
                            PreviousY = NextY;
                        }
                        auto* Joints = NewObject<UProceduralMeshComponent>(this, TEXT("DemoApronSealedJoints"));
                        Joints->SetupAttachment(SceneRoot);
                        Joints->SetMobility(EComponentMobility::Static);
                        Joints->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Joints->SetCastShadow(false);
                        Joints->CreateMeshSection(0, Vertices, Triangles, Normals, UVs, {}, {}, false);
                        Joints->SetMaterial(0, CreateMaterial(FLinearColor(0.18f, 0.19f, 0.20f)));
                        Joints->RegisterComponent();
                        StaticGeometry.Add(Joints);

                    }
                }

                // The C++ surface snapshot can place a runway departure queue
                // west of the taxiway's authored polygon as queue slots accrue.
                // Render a collisionless visual shoulder over that existing
                // simulator-defined queue lane; do not change the airport
                // design, graph, route, or safety model.
                const auto TaxiwayA = std::ranges::find_if(Design.regions,
                    [](const airside::AirportSurfaceRegion& Region) {
                        return Region.id == "TAXIWAY_A" && Region.kind == "taxiway";
                    });
                if (TaxiwayA != Design.regions.end() && TaxiwayA->footprint.size() >= 3
                    && !Design.runways.empty()) {
                    double TaxiMinX = TaxiwayA->footprint.front().x_m;
                    double TaxiMaxX = TaxiMinX;
                    double TaxiMinY = TaxiwayA->footprint.front().y_m;
                    double TaxiMaxY = TaxiMinY;
                    for (const auto& Point : TaxiwayA->footprint) {
                        TaxiMinX = FMath::Min(TaxiMinX, Point.x_m);
                        TaxiMaxX = FMath::Max(TaxiMaxX, Point.x_m);
                        TaxiMinY = FMath::Min(TaxiMinY, Point.y_m);
                        TaxiMaxY = FMath::Max(TaxiMaxY, Point.y_m);
                    }
                    double RunwayMinX = FMath::Min(Design.runways.front().threshold_09.x_m,
                        Design.runways.front().threshold_27.x_m);
                    for (const auto& Runway : Design.runways) {
                        RunwayMinX = FMath::Min(RunwayMinX,
                            FMath::Min(Runway.threshold_09.x_m, Runway.threshold_27.x_m));
                    }
                    if (RunwayMinX < TaxiMinX && TaxiMaxY > TaxiMinY) {
                        // Runway queue snapshots offset aircraft west of the
                        // hold node. Extend only the visual queue pavement to
                        // cover the synthetic fleet's possible queue slots.
                        // The simulator's nodes and reservations stay intact.
                        const double QueueMinX = RunwayMinX
                            - 100.0 * static_cast<double>(Snapshot->aircraft.size());
                        const std::vector<airside::Point2d> QueueLaneFootprint = {
                            {QueueMinX, TaxiMinY}, {TaxiMinX, TaxiMinY},
                            {TaxiMinX, TaxiMaxY}, {QueueMinX, TaxiMaxY}
                        };
                        AddFootprint(TEXT("DemoVisualOnlyDepartureQueuePavement"),
                            QueueLaneFootprint, Taxiway, 8.0);
                        AddLocalSegment(TEXT("DemoVisualOnlyQueueCenterline"),
                            {QueueMinX + 5.0, (TaxiMinY + TaxiMaxY) * 0.5},
                            {TaxiMinX, (TaxiMinY + TaxiMaxY) * 0.5}, 0.28, TaxiMarking, 27.0);
                        UE_LOG(LogRampLab, Display,
                            TEXT("GOAL53_VISUAL_ONLY_DEPARTURE_QUEUE_PAVEMENT x_m=(%.1f,%.1f) y_m=(%.1f,%.1f) collision=false simulator_design_unchanged=true"),
                            QueueMinX, TaxiMinX, TaxiMinY, TaxiMaxY);
                    }
                }

                auto IsOnDesignSurface = [&Design](airside::Point2d Point) {
                    for (const auto& Region : Design.regions) {
                        if (Region.footprint.size() < 3) continue;
                        bool bInside = false;
                        for (std::size_t Current = 0, Previous = Region.footprint.size() - 1;
                            Current < Region.footprint.size(); Previous = Current++) {
                            const auto& A = Region.footprint[Previous];
                            const auto& B = Region.footprint[Current];
                            const bool bCrosses = ((A.y_m > Point.y_m) != (B.y_m > Point.y_m))
                                && (Point.x_m < (B.x_m - A.x_m) * (Point.y_m - A.y_m)
                                    / (B.y_m - A.y_m) + A.x_m);
                            if (bCrosses) bInside = !bInside;
                        }
                        if (bInside) return true;
                    }
                    // Support footprints can describe structures or dedicated
                    // service areas without duplicating a region. Keep all
                    // static landscaping outside those simulator-authored
                    // campus surfaces as well.
                    for (const auto& Area : Design.support_areas) {
                        if (Area.footprint.size() < 3) continue;
                        bool bInside = false;
                        for (std::size_t Current = 0, Previous = Area.footprint.size() - 1;
                            Current < Area.footprint.size(); Previous = Current++) {
                            const auto& A = Area.footprint[Previous];
                            const auto& B = Area.footprint[Current];
                            const bool bCrosses = ((A.y_m > Point.y_m) != (B.y_m > Point.y_m))
                                && (Point.x_m < (B.x_m - A.x_m) * (Point.y_m - A.y_m)
                                    / (B.y_m - A.y_m) + A.x_m);
                            if (bCrosses) bInside = !bInside;
                        }
                        if (bInside) return true;
                    }
                    return false;
                };
                auto IsNearSupportFootprint = [&Design](airside::Point2d Point, double ClearanceMeters) {
                    const double ClearanceSquared = ClearanceMeters * ClearanceMeters;
                    for (const auto& Area : Design.support_areas) {
                        if (Area.footprint.size() < 2) continue;
                        for (std::size_t Current = 0, Previous = Area.footprint.size() - 1;
                            Current < Area.footprint.size(); Previous = Current++) {
                            const auto& A = Area.footprint[Previous];
                            const auto& B = Area.footprint[Current];
                            const double EdgeX = B.x_m - A.x_m;
                            const double EdgeY = B.y_m - A.y_m;
                            const double EdgeLengthSquared = EdgeX * EdgeX + EdgeY * EdgeY;
                            const double Projection = EdgeLengthSquared > 1e-9
                                ? FMath::Clamp(((Point.x_m - A.x_m) * EdgeX + (Point.y_m - A.y_m) * EdgeY)
                                    / EdgeLengthSquared, 0.0, 1.0) : 0.0;
                            const double OffsetX = Point.x_m - (A.x_m + Projection * EdgeX);
                            const double OffsetY = Point.y_m - (A.y_m + Projection * EdgeY);
                            if (OffsetX * OffsetX + OffsetY * OffsetY <= ClearanceSquared) return true;
                        }
                    }
                    return false;
                };

                // The fictional airport sits in a larger turf envelope. Add a
                // restrained, static tree line beyond all simulator-authored
                // surfaces to give the airport a readable boundary at overview
                // distance. These instances have no collision or sim meaning.
                const FLinearColor CanopyColors[] = {
                    FLinearColor(0.055f, 0.18f, 0.060f), FLinearColor(0.068f, 0.22f, 0.074f),
                    FLinearColor(0.078f, 0.25f, 0.086f)};
                const auto TrunkMaterial = CreateMaterial(FLinearColor(0.16f, 0.095f, 0.055f));
                UHierarchicalInstancedStaticMeshComponent* TreeInstances[UE_ARRAY_COUNT(CanopyColors)]{};
                for (int32 Variant = 0; Variant < UE_ARRAY_COUNT(CanopyColors); ++Variant) {
                    TreeInstances[Variant] = NewObject<UHierarchicalInstancedStaticMeshComponent>(
                        this, *FString::Printf(TEXT("DemoBroadleafTrees_%d"), Variant));
                    TreeInstances[Variant]->SetupAttachment(SceneRoot);
                    TreeInstances[Variant]->SetStaticMesh(BroadleafTreeMesh);
                    TreeInstances[Variant]->SetMobility(EComponentMobility::Static);
                    TreeInstances[Variant]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    TreeInstances[Variant]->SetCastShadow(false);
                    if (BroadleafTreeMaterials.IsValidIndex(Variant)) {
                        TreeInstances[Variant]->SetMaterial(0, BroadleafTreeMaterials[Variant]);
                    } else {
                        TreeInstances[Variant]->SetMaterial(0, TrunkMaterial);
                        TreeInstances[Variant]->SetMaterial(1, CreateMaterial(CanopyColors[Variant]));
                        TreeInstances[Variant]->SetMaterial(2, CreateMaterial(FLinearColor(
                            CanopyColors[Variant].R * 0.78f,
                            CanopyColors[Variant].G * 0.82f,
                            CanopyColors[Variant].B * 0.78f)));
                        TreeInstances[Variant]->SetMaterial(3, CreateMaterial(FLinearColor(
                            FMath::Min(CanopyColors[Variant].R * 1.15f, 1.0f),
                            FMath::Min(CanopyColors[Variant].G * 1.12f, 1.0f),
                            FMath::Min(CanopyColors[Variant].B * 1.15f, 1.0f))));
                    }
                    StaticGeometry.Add(TreeInstances[Variant]);
                }
                UHierarchicalInstancedStaticMeshComponent* NearFieldTreeInstances = nullptr;
                if (NearFieldBroadleafTreeMesh != nullptr) {
                    NearFieldTreeInstances = NewObject<UHierarchicalInstancedStaticMeshComponent>(
                        this, TEXT("DemoNearFieldBroadleafTrees"));
                    NearFieldTreeInstances->SetupAttachment(SceneRoot);
                    NearFieldTreeInstances->SetStaticMesh(NearFieldBroadleafTreeMesh);
                    NearFieldTreeInstances->SetMobility(EComponentMobility::Static);
                    NearFieldTreeInstances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    NearFieldTreeInstances->SetCastShadow(false);
                    StaticGeometry.Add(NearFieldTreeInstances);
                }
                int32 TreeCount = 0;
                int32 NearFieldTreeCount = 0;
                int32 ParkingCarCount = 0;
                int32 ParkingStallCount = 0;
                const double TerrainGradeOffsetCm = FRampLabAirportPlacement::Load().OperationalLayerHeightCm - 7.0;
                const bool bUsingPolyHavenTree = !BroadleafTreeMaterials.IsEmpty();
                auto AddTree = [&IsOnDesignSurface, &IsNearSupportFootprint, &ToLocal, TerrainGradeOffsetCm,
                    TreeInstances, &TreeCount, NearFieldTreeInstances, &NearFieldTreeCount, bUsingPolyHavenTree](
                    double X, double Y, uint32 Seed) {
                    uint32 Pattern = Seed * 0x9e3779b9u + 0x7f4a7c15u;
                    Pattern ^= Pattern >> 16;
                    X += (static_cast<double>((Pattern >> 4) & 0xffffu) / 65535.0 - 0.5) * 12.0;
                    Y += (static_cast<double>((Pattern >> 12) & 0xffffu) / 65535.0 - 0.5) * 12.0;
                    const airside::Point2d Point{X, Y};
                    // Keep the airfield clear of isolated trees. Planting is
                    // confined to the landside and the distant perimeter.
                    if ((FMath::Abs(X) < 750.0 && Y > -80.0 && Y < 440.0)
                        || IsOnDesignSurface(Point) || IsNearSupportFootprint(Point, 20.0)) return;
                    const FVector Ground = ToLocal({X, Y},
                        DemoAirportTerrainHeightMeters(X, Y) * 100.0 + TerrainGradeOffsetCm);
                    const int32 Variant = static_cast<int32>((Pattern >> 24) % UE_ARRAY_COUNT(TreeInstances));
                    const bool bNearField = NearFieldTreeInstances != nullptr && IsNearSupportFootprint(Point, 45.0);
                    const float TreeScale = bNearField ? 1.75f : (bUsingPolyHavenTree ? 2.0f : 1.0f);
                    const float ScaleXY = TreeScale * (0.82f + static_cast<float>((Pattern >> 6) % 42u) / 100.0f);
                    const float ScaleZ = TreeScale * (0.84f + static_cast<float>((Pattern >> 14) % 38u) / 100.0f);
                    const float Yaw = static_cast<float>((Pattern >> 20) % 360u);
                    const FTransform TreeTransform(FRotator(0.0f, Yaw, 0.0f), Ground,
                        FVector(ScaleXY, ScaleXY * (0.92f + 0.08f * ((Pattern >> 2) & 1u)), ScaleZ));
                    if (bNearField) {
                        NearFieldTreeInstances->AddInstance(TreeTransform);
                        ++NearFieldTreeCount;
                    } else {
                        TreeInstances[Variant]->AddInstance(TreeTransform);
                    }
                    ++TreeCount;
                };
                // Landside woodlots follow the outer campus boundary. Their
                // varying widths and open sections suggest field boundaries.
                // No trees are placed on operating surfaces.
                double CampusMinX = TNumericLimits<double>::Max();
                double CampusMaxX = TNumericLimits<double>::Lowest();
                double CampusMinY = TNumericLimits<double>::Max();
                double CampusMaxY = TNumericLimits<double>::Lowest();
                auto IncludeCampusFootprint = [&CampusMinX, &CampusMaxX, &CampusMinY, &CampusMaxY](
                    const std::vector<airside::Point2d>& Footprint) {
                    for (const auto& Point : Footprint) {
                        CampusMinX = FMath::Min(CampusMinX, Point.x_m);
                        CampusMaxX = FMath::Max(CampusMaxX, Point.x_m);
                        CampusMinY = FMath::Min(CampusMinY, Point.y_m);
                        CampusMaxY = FMath::Max(CampusMaxY, Point.y_m);
                    }
                };
                for (const auto& Region : Design.regions) IncludeCampusFootprint(Region.footprint);
                for (const auto& Area : Design.support_areas) IncludeCampusFootprint(Area.footprint);
                if (CampusMinX < CampusMaxX && CampusMinY < CampusMaxY) {
                    int32 ShelterbeltTrees = 0;
                    // Irregular woodlots follow the landside field boundary.
                    // Width and offset vary along each stand, with open gaps
                    // between stands for access and agricultural fields.
                    constexpr double Centers[] = {0.08, 0.29, 0.54, 0.77, 0.94};
                    constexpr double Lengths[] = {0.12, 0.15, 0.19, 0.13, 0.08};
                    constexpr double Widths[] = {22.0, 36.0, 27.0, 42.0, 19.0};
                    const double Span = CampusMaxX - CampusMinX + 360.0;
                    for (int32 Stand = 0; Stand < UE_ARRAY_COUNT(Centers); ++Stand) {
                        for (int32 Column = 0; Column < 75; ++Column) {
                            const double T = (Column + 0.5) / 75.0;
                            const double X = CampusMinX - 180.0
                                + Span * (Centers[Stand] + (T - 0.5) * Lengths[Stand]);
                            const double Taper = std::pow(std::sin(T * UE_PI), 0.55);
                            const double CenterY = CampusMaxY + 105.0
                                + 23.0 * std::sin(T * 4.3 + Stand * 1.7);
                            const double HalfWidth = Widths[Stand] * Taper
                                * (0.85 + 0.15 * std::sin(T * 13.0 + Stand));
                            for (int32 Row = 0; Row < 13; ++Row) {
                                const uint32 Hash = FieldHash(Column, Row, 0x53b8u + Stand);
                                const double Across = (Row - 6.0) / 6.5;
                                const double Edge = 1.0 - std::abs(Across);
                                if (static_cast<double>(Hash & 65535u) / 65535.0
                                    > 0.36 + 0.56 * Edge) continue;
                                const double Y = CenterY + Across * HalfWidth
                                    + (static_cast<double>((Hash >> 16) & 255u) / 255.0 - 0.5) * 5.0;
                                const int32 Before = TreeCount;
                                AddTree(X, Y, 0x53a70000u + Stand * 975u + Column * 13u + Row);
                                ShelterbeltTrees += TreeCount - Before;
                            }
                        }
                    }
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_LANDSIDE_SHELTERBELTS trees=%d collision=false simulator_entity=false"),
                        ShelterbeltTrees);
                }

                // Distant woodland follows the rolling terrain. Irregular,
                // overlapping stands break up the bare horizon without placing
                // trees on the operational airport or adding simulator entities.
                struct FWoodlandStand { double X, Y, RadiusX, RadiusY, Angle; };
                constexpr FWoodlandStand Woodland[] = {
                    {-2150, -1250, 310, 145, 0.5}, {-1650, -2400, 380, 155, 1.2},
                    {-650, -3100, 430, 180, 0.2}, {850, -2750, 330, 170, -0.5},
                    {2200, -1550, 380, 155, 0.8}, {2450, -150, 300, 165, 1.5},
                    {2050, 1250, 370, 175, 1.0}, {1450, 2450, 410, 180, -0.7},
                    {350, 2900, 420, 165, 0.3}, {-800, 2650, 390, 190, -0.5},
                    {-1850, 1900, 360, 160, 0.8}, {-2450, 550, 340, 160, 1.4}
                };
                constexpr uint32 TreesPerWoodland = 360;
                constexpr double WoodlandGoldenAngle = 2.39996322972865332;
                for (uint32 Stand = 0; Stand < UE_ARRAY_COUNT(Woodland); ++Stand) {
                    const auto& Patch = Woodland[Stand];
                    const double C = std::cos(Patch.Angle), S = std::sin(Patch.Angle);
                    for (uint32 Tree = 0; Tree < TreesPerWoodland; ++Tree) {
                        const double Angle = WoodlandGoldenAngle * Tree + Stand * 0.83;
                        const double Radius = std::sqrt((Tree + 0.5) / TreesPerWoodland)
                            * (1.0 + 0.13 * std::sin(3.0 * Angle + Stand)
                                + 0.08 * std::cos(5.0 * Angle));
                        const double U = Patch.RadiusX * Radius * std::cos(Angle);
                        const double V = Patch.RadiusY * Radius * std::sin(Angle);
                        AddTree(Patch.X + C * U - S * V, Patch.Y + S * U + C * V,
                            0x53b80000u + Stand * TreesPerWoodland + Tree);
                    }
                }

                // Populate all static instances before registering each HISM so
                // Unreal builds one spatial cluster tree per material variant.
                for (UHierarchicalInstancedStaticMeshComponent* Trees : TreeInstances) {
                    Trees->RegisterComponent();
                }

                // A small landside lot extends from the simulator-derived
                // terminal footprint. The access pavement, paint and parked
                // passenger cars are synthetic static dressing with no route,
                // collision or simulator-entity meaning.
                const auto TerminalArea = std::ranges::find_if(Design.support_areas,
                    [](const auto& Area) { return Area.kind == "terminal_apron" && !Area.footprint.empty(); });
                if (TerminalArea != Design.support_areas.end()) {
                    double MinX = TerminalArea->footprint.front().x_m;
                    double MaxX = MinX;
                    double MaxY = TerminalArea->footprint.front().y_m;
                    for (const auto& Point : TerminalArea->footprint) {
                        MinX = FMath::Min(MinX, Point.x_m);
                        MaxX = FMath::Max(MaxX, Point.x_m);
                        MaxY = FMath::Max(MaxY, Point.y_m);
                    }
                    const double ParkingWidthMeters = FMath::Clamp((MaxX - MinX) * 0.62, 130.0, 170.0);
                    const double ParkingCenterX = (MinX + MaxX) * 0.5;
                    const double ParkingMinX = ParkingCenterX - ParkingWidthMeters * 0.5;
                    const double ParkingMaxX = ParkingCenterX + ParkingWidthMeters * 0.5;
                    const double ParkingMinY = MaxY + 12.0;
                    constexpr double StallWidthMeters = 2.8;
                    constexpr double StallDepthMeters = 5.5;
                    constexpr double AisleWidthMeters = 6.5;
                    const int32 StallColumns = FMath::FloorToInt(ParkingWidthMeters / StallWidthMeters);
                    const double StallPitch = ParkingWidthMeters / StallColumns;
                    const double ParkingDepthMeters = StallDepthMeters * 2.0 + AisleWidthMeters;
                    const double ParkingMaxY = ParkingMinY + ParkingDepthMeters;
                    const double ParkingCenterY = (ParkingMinY + ParkingMaxY) * 0.5;
                    auto* ParkingSurface = CreatePavementMaterial(AsphaltTexture,
                        FLinearColor(1.14f, 1.19f, 1.20f), FLinearColor(0.11f, 0.12f, 0.13f), 0.91f, 1.0f);
                    AddBox(TEXT("DemoTerminalParkingLot"), ToLocal({ParkingCenterX, ParkingCenterY}, 8.0),
                        FVector(ParkingWidthMeters, ParkingMaxY - ParkingMinY, 0.28), 0.0f, ParkingSurface);
                    AddBox(TEXT("DemoTerminalParkingAccess"), ToLocal({ParkingCenterX, MaxY + 6.0}, 8.0),
                        FVector(24.0, 12.0, 0.28), 0.0f, ParkingSurface);

                    const double AisleMinY = ParkingMinY + StallDepthMeters;
                    const double AisleMaxY = AisleMinY + AisleWidthMeters;
                    for (int32 Column = 0; Column <= StallColumns; ++Column) {
                        const double X = ParkingMinX + Column * StallPitch;
                        AddLocalSegment(FString::Printf(TEXT("DemoParkingStallLower_%02d"), Column),
                            {X, ParkingMinY}, {X, AisleMinY}, 0.12, Marking, 24.0);
                        AddLocalSegment(FString::Printf(TEXT("DemoParkingStallUpper_%02d"), Column),
                            {X, AisleMaxY}, {X, ParkingMaxY}, 0.12, Marking, 24.0);
                    }
                    ParkingStallCount = StallColumns * 2;

                    UInstancedStaticMeshComponent* CarInstances[4]{};
                    for (int32 Variant = 0; Variant < UE_ARRAY_COUNT(CarInstances); ++Variant) {
                        UStaticMesh* Mesh = TerminalParkedCarMeshes.IsValidIndex(Variant)
                            ? TerminalParkedCarMeshes[Variant].Get() : nullptr;
                        if (Mesh == nullptr) continue;
                        CarInstances[Variant] = NewObject<UInstancedStaticMeshComponent>(
                            this, *FString::Printf(TEXT("DemoTerminalParkedCars_%d"), Variant));
                        CarInstances[Variant]->SetupAttachment(SceneRoot);
                        CarInstances[Variant]->SetStaticMesh(Mesh);
                        CarInstances[Variant]->SetMobility(EComponentMobility::Static);
                        CarInstances[Variant]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        CarInstances[Variant]->RegisterComponent();
                        StaticGeometry.Add(CarInstances[Variant]);
                    }
                    for (int32 Row = 0; Row < 2; ++Row) {
                        const double RowStartY = Row == 0 ? ParkingMinY : AisleMaxY;
                        const double CarY = RowStartY + StallDepthMeters * 0.5;
                        const float Yaw = Row == 0 ? 90.0f : -90.0f;
                        for (int32 Column = 0; Column < StallColumns; ++Column) {
                            uint32 Pattern = static_cast<uint32>(Column + 1) * 0x9e3779b9u
                                + static_cast<uint32>(Row + 3) * 0x7f4a7c15u;
                            Pattern ^= Pattern >> 16;
                            Pattern *= 0x45d9f3bu;
                            Pattern ^= Pattern >> 16;
                            // Keep a plausible mix of empty stalls while avoiding
                            // the obvious checkerboard and repeating color cycle.
                            if ((Pattern % 100u) >= 52u) continue;
                            const double CarX = ParkingMinX + (Column + 0.5) * StallPitch;
                            const int32 Variant = static_cast<int32>((Pattern >> 8) % UE_ARRAY_COUNT(CarInstances));
                            if (UStaticMesh* Mesh = TerminalParkedCarMeshes.IsValidIndex(Variant)
                                    ? TerminalParkedCarMeshes[Variant].Get() : nullptr;
                                Mesh != nullptr && CarInstances[Variant] != nullptr) {
                                const double GroundedZ = -Mesh->GetBoundingBox().Min.Z + 3.0;
                                const float StallYaw = Yaw + (static_cast<float>((Pattern >> 20) % 9u) - 4.0f) * 0.75f;
                                CarInstances[Variant]->AddInstance(FTransform(FRotator(0.0f, StallYaw, 0.0f),
                                    ToLocal({CarX, CarY}, GroundedZ), FVector::OneVector));
                                ++ParkingCarCount;
                            }
                        }
                    }

                    // Continue the terminal parking access into the surrounding
                    // synthetic landscape. This landside road is static visual
                    // scenery; it is not added to simulator routing or collision.
                    const airside::Point2d AccessRoad[] = {
                        {ParkingCenterX, ParkingMaxY + 2.0},
                        {ParkingCenterX + 10.0, ParkingMaxY + 90.0},
                        {ParkingCenterX + 34.0, ParkingMaxY + 205.0},
                        {ParkingCenterX + 38.0, ParkingMaxY + 360.0},
                        {ParkingCenterX + 12.0, ParkingMaxY + 545.0},
                        {ParkingCenterX - 8.0, ParkingMaxY + 770.0},
                        {ParkingCenterX + 4.0, ParkingMaxY + 1010.0}
                    };
                    auto* AccessRoadSurface = CreatePavementMaterial(AsphaltTexture,
                        FLinearColor(1.12f, 1.15f, 1.17f), FLinearColor(0.095f, 0.103f, 0.105f), 0.93f, 1.0f);
                    for (int32 Segment = 0; Segment < UE_ARRAY_COUNT(AccessRoad) - 1; ++Segment) {
                        const auto A = AccessRoad[Segment];
                        const auto B = AccessRoad[Segment + 1];
                        const double DX = B.x_m - A.x_m;
                        const double DY = B.y_m - A.y_m;
                        const double Length = FMath::Sqrt(DX * DX + DY * DY);
                        if (Length < 1.0) continue;
                        const double NormalX = -DY / Length;
                        const double NormalY = DX / Length;
                        AddLocalSegment(FString::Printf(TEXT("DemoLandsideAccessRoad_%d"), Segment),
                            A, B, 10.0, AccessRoadSurface, 12.0);
                        for (const double Side : {-1.0, 1.0}) {
                            const airside::Point2d Offset{NormalX * Side * 4.9, NormalY * Side * 4.9};
                            AddLocalSegment(FString::Printf(TEXT("DemoLandsideAccessRoadEdge_%d_%d"),
                                    Segment, static_cast<int32>(Side)),
                                {A.x_m + Offset.x_m, A.y_m + Offset.y_m},
                                {B.x_m + Offset.x_m, B.y_m + Offset.y_m}, 0.14, Marking, 25.0);
                        }
                        for (double Along = 7.0; Along < Length - 4.0; Along += 19.0) {
                            const double T0 = Along / Length;
                            const double T1 = FMath::Min((Along + 7.0) / Length, 1.0);
                            AddLocalSegment(FString::Printf(TEXT("DemoLandsideAccessRoadCenter_%d_%d"),
                                    Segment, FMath::RoundToInt(Along)),
                                {A.x_m + DX * T0, A.y_m + DY * T0},
                                {A.x_m + DX * T1, A.y_m + DY * T1}, 0.16, TaxiMarking, 26.0);
                        }
                    }
                }

                auto CreateLightBatch = [this](const FName Name, const FLinearColor Color) {
                    auto* Batch = NewObject<UInstancedStaticMeshComponent>(this, Name);
                    Batch->SetupAttachment(SceneRoot);
                    Batch->SetStaticMesh(CylinderMesh);
                    Batch->SetMobility(EComponentMobility::Static);
                    Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Batch->SetMaterial(0, CreateMaterial(Color));
                    Batch->RegisterComponent();
                    return Batch;
                };
                auto* RunwayEdgeLights = CreateLightBatch(TEXT("DemoRunwayEdgeLights"),
                    FLinearColor(0.86f, 0.83f, 0.68f));
                auto* TaxiwayEdgeLights = CreateLightBatch(TEXT("DemoTaxiwayEdgeLights"),
                    FLinearColor(0.055f, 0.25f, 0.82f));
                auto* ServiceRoadSurface = CreatePavementMaterial(AsphaltTexture,
                    FLinearColor(1.70f, 1.78f, 1.72f), FLinearColor(0.095f, 0.104f, 0.101f), 0.93f, 1.0f);
                int32 RunwayLightCount = 0;
                int32 TaxiwayLightCount = 0;
                TSet<FString> MarkedConnections;
                for (const auto& Road : Snapshot->roads) {
                    const uint32 Low = FMath::Min(Road.source.value(), Road.destination.value());
                    const uint32 High = FMath::Max(Road.source.value(), Road.destination.value());
                    const FString Key = FString::Printf(TEXT("%u-%u"), Low, High);
                    if (MarkedConnections.Contains(Key)) continue;
                    MarkedConnections.Add(Key);
                    std::vector<airside::Point2d> Points = Road.centerline;
                    if (Points.size() < 2) {
                        const auto From = std::ranges::find(Snapshot->road_nodes, Road.source, &airside::RoadNodeSnapshot::id);
                        const auto To = std::ranges::find(Snapshot->road_nodes, Road.destination, &airside::RoadNodeSnapshot::id);
                        if (From == Snapshot->road_nodes.end() || To == Snapshot->road_nodes.end()) continue;
                        Points = {From->position_m, To->position_m};
                    }
                    UMaterialInstanceDynamic* RoadSurface = Road.surface_type.find("taxiway") != std::string::npos
                        || Road.surface_type.find("asphalt") != std::string::npos ? Taxiway
                        : ServiceRoadSurface;
                    for (std::size_t Index = 1; Index < Points.size(); ++Index) {
                        const auto Start = Points[Index - 1], End = Points[Index];
                        const double DX = End.x_m - Start.x_m, DY = End.y_m - Start.y_m;
                        const double Length = FMath::Sqrt(DX * DX + DY * DY);
                        if (Length < 0.1 || Road.width_m <= 0.0) continue;
                        // Split at exact surface boundaries. A midpoint-only test
                        // left gaps up to half a segment long at pavement joins.
                        TArray<double> Breaks;
                        const int32 Pieces = FMath::Max(1, FMath::CeilToInt(Length / 12.0));
                        for (int32 Piece = 0; Piece <= Pieces; ++Piece)
                            Breaks.Add(static_cast<double>(Piece) / Pieces);
                        for (const auto& Region : Design.regions) {
                            for (std::size_t Edge = 0; Edge < Region.footprint.size(); ++Edge) {
                                const auto P = Region.footprint[Edge];
                                const auto Q = Region.footprint[(Edge + 1) % Region.footprint.size()];
                                const double EX = Q.x_m - P.x_m, EY = Q.y_m - P.y_m;
                                const double Denominator = DX * EY - DY * EX;
                                if (std::abs(Denominator) < 1e-8) continue;
                                const double PX = P.x_m - Start.x_m, PY = P.y_m - Start.y_m;
                                const double T = (PX * EY - PY * EX) / Denominator;
                                const double U = (PX * DY - PY * DX) / Denominator;
                                if (T > 0.0 && T < 1.0 && U >= 0.0 && U <= 1.0) Breaks.Add(T);
                            }
                        }
                        Breaks.Sort();
                        for (int32 Piece = 1; Piece < Breaks.Num(); ++Piece) {
                            const double From = Breaks[Piece - 1], To = Breaks[Piece];
                            if ((To - From) * Length < 0.05) continue;
                            const double MidT = (From + To) * 0.5;
                            const airside::Point2d Mid{Start.x_m + DX * MidT, Start.y_m + DY * MidT};
                            if (IsOnDesignSurface(Mid)) continue;
                            const airside::Point2d A{Start.x_m + DX * From, Start.y_m + DY * From};
                            const airside::Point2d B{Start.x_m + DX * To, Start.y_m + DY * To};
                            AddLocalSegment(TEXT("DemoGraphDerivedPavement"), A, B, Road.width_m, RoadSurface, 12.0);
                        }
                    }
                    UMaterialInstanceDynamic* Centerline = Road.aircraft_allowed ? TaxiMarking : Marking;
                    // Stand access edges continue to the gate in the simulator.
                    // The painted lead-in stops at the stand stop bar instead.
                    // Render the graph centerline only up to the apron edge;
                    // the stand-specific paint below supplies the remaining line.
                    const bool bStandAccess = Road.aircraft_allowed && std::ranges::any_of(Design.stands,
                        [&](const auto& Stand) { return Stand.node == Road.source || Stand.node == Road.destination; });
                    double ApronEntryY = TNumericLimits<double>::Max();
                    if (bStandAccess && ApronRegion != Design.regions.end()) {
                        for (const auto& Point : ApronRegion->footprint)
                            ApronEntryY = FMath::Min(ApronEntryY, Point.y_m);
                    }
                    for (std::size_t Index = 1; Index < Points.size(); ++Index) {
                        auto Start = Points[Index - 1], End = Points[Index];
                        if (bStandAccess && ApronEntryY < TNumericLimits<double>::Max()) {
                            if (Start.y_m >= ApronEntryY && End.y_m >= ApronEntryY) continue;
                            if ((Start.y_m < ApronEntryY) != (End.y_m < ApronEntryY)) {
                                const double T = (ApronEntryY - Start.y_m) / (End.y_m - Start.y_m);
                                const airside::Point2d Cut{Start.x_m + T * (End.x_m - Start.x_m), ApronEntryY};
                                if (Start.y_m >= ApronEntryY) Start = Cut;
                                else End = Cut;
                            }
                        }
                        const double Length = FMath::Sqrt(FMath::Square(End.x_m - Start.x_m) + FMath::Square(End.y_m - Start.y_m));
                        if (Length < 0.1) continue;
                        const double UnitX = (End.x_m - Start.x_m) / Length;
                        const double UnitY = (End.y_m - Start.y_m) / Length;
                        if (Road.aircraft_allowed || Road.crosses_runway) {
                            AddLocalSegment(TEXT("DemoTaxiCenterline"), Start, End, 0.28, Centerline, 27.0);
                        } else {
                            for (double Along = 0.0; Along < Length; Along += 24.0) {
                                const double DashEnd = FMath::Min(Along + 11.0, Length);
                                AddLocalSegment(TEXT("DemoServiceRoadDash"), {Start.x_m + UnitX * Along, Start.y_m + UnitY * Along},
                                    {Start.x_m + UnitX * DashEnd, Start.y_m + UnitY * DashEnd}, 0.20, Centerline, 26.0);
                            }
                            // Paint the edges of the simulator's existing
                            // service roads. Leave junctions open and use
                            // the authored width, so the paint never defines
                            // a new route or changes vehicle clearance.
                            const double Inset = FMath::Min(0.45, Road.width_m * 0.12);
                            const double HalfLane = Road.width_m * 0.5 - Inset;
                            const double Trim = FMath::Min(6.0, Length * 0.25);
                            if (HalfLane > 0.5 && Length > Trim * 2.0 + 1.0) {
                                for (const double Side : {-1.0, 1.0}) {
                                    const double OffsetX = -UnitY * HalfLane * Side;
                                    const double OffsetY = UnitX * HalfLane * Side;
                                    AddLocalSegment(TEXT("DemoServiceRoadEdge"),
                                        {Start.x_m + UnitX * Trim + OffsetX, Start.y_m + UnitY * Trim + OffsetY},
                                        {End.x_m - UnitX * Trim + OffsetX, End.y_m - UnitY * Trim + OffsetY},
                                        0.13, Marking, 26.0);
                                }
                            }
                        }
                        if (Road.aircraft_allowed) {
                            const double SideX = -UnitY * Road.width_m * 0.5;
                            const double SideY = UnitX * Road.width_m * 0.5;
                            for (double Along = 15.0; Along < Length - 7.5; Along += 30.0) {
                                for (const double Side : {-1.0, 1.0}) {
                                    const airside::Point2d LightPosition{
                                        Start.x_m + UnitX * Along + SideX * Side,
                                        Start.y_m + UnitY * Along + SideY * Side};
                                    TaxiwayEdgeLights->AddInstance(FTransform(FRotator::ZeroRotator,
                                        ToLocal(LightPosition, 42.0), FVector(0.12, 0.12, 0.08)));
                                    ++TaxiwayLightCount;
                                }
                            }
                        }
                    }
                }

                // Sweep the pavement corners where authored aircraft connectors
                // meet the taxiway and apron. These collisionless visual fillets
                // soften the grass corners without changing any route or width.
                TSet<FString> PavementFilletKeys;
                int32 PavementFilletCount = 0;
                for (const auto& Region : Design.regions) {
                    const bool bApron = Region.kind == "apron";
                    const bool bTaxiway = Region.id == "TAXIWAY_A" && Region.kind == "taxiway";
                    if ((!bApron && !bTaxiway) || Region.footprint.size() != 4) continue;
                    double MinX = Region.footprint.front().x_m, MaxX = MinX;
                    double MinY = Region.footprint.front().y_m, MaxY = MinY;
                    for (const auto& P : Region.footprint) {
                        MinX = FMath::Min(MinX, P.x_m); MaxX = FMath::Max(MaxX, P.x_m);
                        MinY = FMath::Min(MinY, P.y_m); MaxY = FMath::Max(MaxY, P.y_m);
                    }
                    const double Boundaries[] = {MinY, MaxY};
                    for (const auto& Road : Snapshot->roads) {
                        if (!Road.aircraft_allowed || Road.width_m < 8.0 || Road.centerline.size() < 2) continue;
                        for (std::size_t Segment = 1; Segment < Road.centerline.size(); ++Segment) {
                            const auto A = Road.centerline[Segment - 1], B = Road.centerline[Segment];
                            const double DX = B.x_m - A.x_m, DY = B.y_m - A.y_m;
                            if (std::abs(DY) < 1.0 || std::abs(DX) > std::abs(DY) * 0.05) continue;
                            for (int32 Boundary = 0; Boundary < 2; ++Boundary) {
                                if (bApron && Boundary != 0) continue;
                                const double Y = Boundaries[Boundary];
                                const double Direction = Boundary == 0 ? -1.0 : 1.0;
                                if ((A.y_m - Y) * (B.y_m - Y) >= 0.0) continue;
                                const double X = A.x_m + DX * ((Y - A.y_m) / DY);
                                const double Radius = bApron ? 20.0 : 15.0;
                                if (X < MinX + Road.width_m * 0.5 + Radius
                                    || X > MaxX - Road.width_m * 0.5 - Radius) continue;
                                const double OutsideLength = Direction < 0.0
                                    ? Y - FMath::Min(A.y_m, B.y_m) : FMath::Max(A.y_m, B.y_m) - Y;
                                if (OutsideLength < Radius + 0.5) continue;
                                const FString Key = FString::Printf(TEXT("%s_%d_%d"),
                                    UTF8_TO_TCHAR(Region.id.c_str()), Boundary, FMath::RoundToInt(X));
                                if (PavementFilletKeys.Contains(Key)) continue;
                                PavementFilletKeys.Add(Key);
                                for (const double Side : {-1.0, 1.0}) {
                                    const double EdgeX = X + Side * Road.width_m * 0.5;
                                    std::vector<airside::Point2d> Fillet{{EdgeX, Y}};
                                    constexpr int32 Steps = 12;
                                    for (int32 Step = 0; Step <= Steps; ++Step) {
                                        const double Angle = (UE_PI * 0.5) * Step / Steps;
                                        Fillet.push_back({EdgeX + Side * Radius * (1.0 - std::cos(Angle)),
                                            Y + Direction * Radius * (1.0 - std::sin(Angle))});
                                    }
                                    AddFootprint(TEXT("DemoVisualOnlyTaxiFillet_") + Key
                                        + (Side < 0.0 ? TEXT("_L") : TEXT("_R")), Fillet, Taxiway, 12.0);
                                    ++PavementFilletCount;
                                }
                            }
                        }
                    }
                }
                UE_LOG(LogRampLab, Display,
                    TEXT("GOAL53_TAXI_FILLET count=%d collision=false simulator_design_unchanged=true"),
                    PavementFilletCount);

                for (const auto& Runway : Design.runways) {
                    const double HalfWidth = Runway.width_m * 0.5;
                    const double RunwayDX = Runway.threshold_27.x_m - Runway.threshold_09.x_m;
                    const double RunwayDY = Runway.threshold_27.y_m - Runway.threshold_09.y_m;
                    const double RunwayLength = FMath::Sqrt(RunwayDX * RunwayDX + RunwayDY * RunwayDY);
                    const double SideX = -RunwayDY / RunwayLength * HalfWidth;
                    const double SideY = RunwayDX / RunwayLength * HalfWidth;
                    for (double Along = 15.0; Along < RunwayLength - 7.5; Along += 30.0) {
                        const double Fraction = Along / RunwayLength;
                        const double X = Runway.threshold_09.x_m + RunwayDX * Fraction;
                        const double Y = Runway.threshold_09.y_m + RunwayDY * Fraction;
                        for (const double Side : {-1.0, 1.0}) {
                            RunwayEdgeLights->AddInstance(FTransform(FRotator::ZeroRotator,
                                ToLocal({X + SideX * Side, Y + SideY * Side}, 42.0),
                                FVector(0.15, 0.15, 0.08)));
                            ++RunwayLightCount;
                        }
                    }
                    // Paint is projected in the runway's own frame. The
                    // markings remain visual-only and follow the authored
                    // thresholds and width even if the runway is rotated.
                    const double ForwardX = RunwayDX / RunwayLength;
                    const double ForwardY = RunwayDY / RunwayLength;
                    const double RightX = ForwardY, RightY = -ForwardX;
                    auto RunwayPoint = [&](double Along, double Across) -> airside::Point2d {
                        return {Runway.threshold_09.x_m + ForwardX * Along + RightX * Across,
                            Runway.threshold_09.y_m + ForwardY * Along + RightY * Across};
                    };
                    // Rubber deposited by repeated touchdowns follows the runway
                    // axis near each threshold. These tapered, irregular streaks
                    // sit below the paint and have no collision or simulator role.
                    struct FTouchdownWearBatch
                    {
                        TArray<FVector> Vertices, Normals;
                        TArray<FVector2D> UVs;
                        TArray<int32> Triangles;
                    };
                    FTouchdownWearBatch WearBatches[2];
                    FRandomStream WearRandom(530917);
                    const double WearZ = OperationalLayerOffsetCm + 10.0;
                    for (const double End : {0.0, RunwayLength}) {
                        const double Direction = End == 0.0 ? 1.0 : -1.0;
                        for (const double Side : {-1.0, 1.0}) {
                            for (int32 Trace = 0; Trace < 65; ++Trace) {
                                const double Start = FMath::Min(RunwayLength * 0.16,
                                    static_cast<double>(WearRandom.FRandRange(55.0f, 155.0f)));
                                const double Length = FMath::Min(RunwayLength * 0.23,
                                    static_cast<double>(WearRandom.FRandRange(22.0f, 115.0f)));
                                const double Across = Side * WearRandom.FRandRange(1.7f,
                                    FMath::Max(1.8f, static_cast<float>(HalfWidth * 0.48)));
                                const double Width = WearRandom.FRandRange(0.045f, 0.24f);
                                const double Drift = WearRandom.FRandRange(-0.22f, 0.22f);
                                FTouchdownWearBatch& Batch = WearBatches[Trace % 4 == 0 ? 1 : 0];
                                const int32 First = Batch.Vertices.Num();
                                constexpr int32 Steps = 6;
                                for (int32 Step = 0; Step <= Steps; ++Step) {
                                    const double T = static_cast<double>(Step) / Steps;
                                    const double Half = Width * 0.5 * FMath::Max(0.015,
                                        FMath::Sin(T * UE_PI));
                                    const double Offset = Across + Drift * T;
                                    const double Along = End + Direction * (Start + Length * T);
                                    for (const double Edge : {-1.0, 1.0}) {
                                        Batch.Vertices.Add(ToLocal(RunwayPoint(Along, Offset + Edge * Half), WearZ));
                                        Batch.Normals.Add(FVector::UpVector);
                                        Batch.UVs.Add(FVector2D(T, Edge > 0.0 ? 1.0 : 0.0));
                                    }
                                    if (Step > 0) {
                                        const int32 A = First + (Step - 1) * 2;
                                        // Both runway directions require the same upward winding.
                                        if (Direction > 0.0)
                                            Batch.Triangles.Append({A, A + 1, A + 2, A + 1, A + 3, A + 2});
                                        else
                                            Batch.Triangles.Append({A, A + 2, A + 1, A + 1, A + 2, A + 3});
                                    }
                                }
                            }
                        }
                    }
                    const FLinearColor WearColors[] = {
                        FLinearColor(0.052f, 0.056f, 0.062f),
                        FLinearColor(0.039f, 0.042f, 0.047f)
                    };
                    for (int32 Index = 0; Index < UE_ARRAY_COUNT(WearBatches); ++Index) {
                        auto& Batch = WearBatches[Index];
                        auto* Wear = NewObject<UProceduralMeshComponent>(this, *FString::Printf(
                            TEXT("DemoRunwayTouchdownWear_%s_%d"), UTF8_TO_TCHAR(Runway.id.c_str()), Index));
                        Wear->SetupAttachment(SceneRoot);
                        Wear->SetMobility(EComponentMobility::Static);
                        Wear->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Wear->SetCastShadow(false);
                        Wear->CreateMeshSection(0, Batch.Vertices, Batch.Triangles,
                            Batch.Normals, Batch.UVs, {}, {}, false);
                        Wear->SetMaterial(0, CreateMaterial(WearColors[Index]));
                        Wear->RegisterComponent();
                        StaticGeometry.Add(Wear);
                    }
                    for (const double Side : {-1.0, 1.0}) {
                        AddLocalSegment(TEXT("DemoRunwayEdge"), RunwayPoint(0.0, Side * (HalfWidth - 0.9)),
                            RunwayPoint(RunwayLength, Side * (HalfWidth - 0.9)), 0.9, Marking);
                    }
                    for (double Along = 90.0; Along + 30.0 < RunwayLength - 90.0; Along += 60.0)
                        AddLocalSegment(TEXT("DemoRunwayCenterline"), RunwayPoint(Along, 0.0),
                            RunwayPoint(Along + 30.0, 0.0), 0.9, Marking);
                    const int32 StripeCount = Runway.width_m >= 45.0 ? 12 : 8;
                    const double StripePitch = (Runway.width_m - 4.0) / StripeCount;
                    for (const double End : {0.0, RunwayLength}) {
                        const double Direction = End == 0.0 ? 1.0 : -1.0;
                        for (int32 Stripe = 0; Stripe < StripeCount; ++Stripe) {
                            const double Across = (Stripe - (StripeCount - 1) * 0.5) * StripePitch;
                            AddLocalSegment(TEXT("DemoRunwayThreshold"), RunwayPoint(End + Direction * 6.0, Across),
                                RunwayPoint(End + Direction * 36.0, Across), 1.8, Marking);
                        }
                        if (RunwayLength > 800.0) {
                            const double Aim = RunwayLength >= 1200.0 ? 300.0 : 150.0;
                            for (const double Side : {-1.0, 1.0}) {
                                const double Across = Side * HalfWidth * 0.56;
                                AddLocalSegment(TEXT("DemoRunwayAimingPoint"), RunwayPoint(End + Direction * Aim, Across),
                                    RunwayPoint(End + Direction * (Aim + 30.0), Across), 4.0, Marking);
                            }
                        }
                    }
                    FString FirstDesignation, SecondDesignation;
                    const FString Designation = UTF8_TO_TCHAR(Runway.designation.c_str());
                    Designation.Split(TEXT("/"), &FirstDesignation, &SecondDesignation);
                    // Flat stroke outlines keep numbers on the pavement and
                    // orient them for the corresponding approach direction.
                    auto PaintDigit = [&](TCHAR Digit, double End, double Direction, double Center) {
                        auto Stroke = [&](double X0, double Y0, double X1, double Y1) {
                            AddLocalSegment(TEXT("DemoRunwayDigit"),
                                RunwayPoint(End + Direction * (46.0 + Y0), Direction * (Center + X0)),
                                RunwayPoint(End + Direction * (46.0 + Y1), Direction * (Center + X1)),
                                0.75, Marking);
                        };
                        if (Digit == '0' || Digit == '9') {
                            const double Bottom = Digit == '9' ? 4.4 : 1.0;
                            Stroke(-1.6, Bottom + 0.7, -1.6, 7.3);
                            Stroke(-1.6, 7.3, -0.9, 8.0);
                            Stroke(-0.9, 8.0, 0.9, 8.0);
                            Stroke(0.9, 8.0, 1.6, 7.3);
                            Stroke(1.6, 7.3, 1.6, Bottom + 0.7);
                            Stroke(1.6, Bottom + 0.7, 0.9, Bottom);
                            Stroke(0.9, Bottom, -0.9, Bottom);
                            Stroke(-0.9, Bottom, -1.6, Bottom + 0.7);
                            if (Digit == '9') {
                                Stroke(1.6, 5.0, 1.6, 1.7);
                                Stroke(1.6, 1.7, 0.9, 1.0);
                                Stroke(0.9, 1.0, -1.2, 1.0);
                            }
                        } else if (Digit == '2') {
                            Stroke(-1.6, 7.2, -0.9, 8.0); Stroke(-0.9, 8.0, 0.9, 8.0);
                            Stroke(0.9, 8.0, 1.6, 7.2); Stroke(1.6, 7.2, 1.6, 5.8);
                            Stroke(1.6, 5.8, -1.6, 1.0); Stroke(-1.6, 1.0, 1.6, 1.0);
                        } else if (Digit == '7') {
                            Stroke(-1.6, 8.0, 1.6, 8.0); Stroke(1.6, 8.0, -1.0, 1.0);
                        }
                    };
                    for (int32 EndIndex = 0; EndIndex < 2; ++EndIndex) {
                        const FString& Digits = EndIndex == 0 ? FirstDesignation : SecondDesignation;
                        const double End = EndIndex == 0 ? 0.0 : RunwayLength;
                        const double Direction = EndIndex == 0 ? 1.0 : -1.0;
                        for (int32 Index = 0; Index < Digits.Len(); ++Index)
                            PaintDigit(Digits[Index], End, Direction, (Index - (Digits.Len() - 1) * 0.5) * 5.2);
                    }
                }

                const auto HoldSignBoard = CreateMaterial(FLinearColor(0.025f, 0.065f, 0.075f));
                const auto HoldSignPost = CreateMaterial(FLinearColor(0.12f, 0.15f, 0.15f));
                const auto HoldSignLegend = CreateMaterial(FLinearColor(0.96f, 0.72f, 0.12f));
                FString HoldRunwayNumber = TEXT("09");
                if (!Design.runways.empty()) {
                    FString Designation = UTF8_TO_TCHAR(Design.runways.front().designation.c_str());
                    FString OppositeDesignation;
                    Designation.Split(TEXT("/"), &HoldRunwayNumber, &OppositeDesignation);
                }
                for (const auto& Hold : Design.hold_points) {
                    const auto Node = std::ranges::find(Snapshot->road_nodes, Hold.node, &airside::RoadNodeSnapshot::id);
                    if (Node == Snapshot->road_nodes.end()) continue;
                    for (const auto& Road : Snapshot->roads) {
                        if (Road.source != Hold.node && Road.destination != Hold.node) continue;
                        const auto OtherId = Road.source == Hold.node ? Road.destination : Road.source;
                        const auto Other = std::ranges::find(Snapshot->road_nodes, OtherId, &airside::RoadNodeSnapshot::id);
                        if (Other == Snapshot->road_nodes.end()) continue;
                        double DX = Other->position_m.x_m - Node->position_m.x_m;
                        double DY = Other->position_m.y_m - Node->position_m.y_m;
                        const double Length = FMath::Sqrt(DX * DX + DY * DY);
                        if (Length < 0.1) continue;
                        DX /= Length; DY /= Length;
                        const double HalfClearance = Hold.protected_clearance_m * 0.5;
                        const double AcrossX = -DY * HalfClearance, AcrossY = DX * HalfClearance;
                        for (int32 Bar = 0; Bar < 4; ++Bar) {
                            const double Along = Bar * 0.65;
                            AddLocalSegment(TEXT("DemoHoldShort"),
                                {Node->position_m.x_m + DX * Along - AcrossX, Node->position_m.y_m + DY * Along - AcrossY},
                                {Node->position_m.x_m + DX * Along + AcrossX, Node->position_m.y_m + DY * Along + AcrossY},
                                0.45, TaxiMarking, 30.0);
                        }

                        // Place a small, non-colliding runway sign outside the
                        // taxiway edge, derived from this simulator hold point.
                        const double SignAcross = HalfClearance + 3.0;
                        const airside::Point2d SignPoint{
                            Node->position_m.x_m - DX * 8.0 - DY * SignAcross,
                            Node->position_m.y_m - DY * 8.0 + DX * SignAcross};
                        const FVector SignLocation = ToLocal(SignPoint, 245.0);
                        const float ApproachYaw = FMath::RadiansToDegrees(FMath::Atan2(-DY, -DX));
                        // Face the panel back toward approaching traffic.
                        const float SignYaw = ApproachYaw + 90.0f;
                        const FString SignId = UTF8_TO_TCHAR(Hold.id.c_str());
                        AddBox(TEXT("DemoHoldSignBoard_") + SignId, SignLocation,
                            FVector(3.2, 0.18, 1.05), SignYaw, HoldSignBoard);
                        const FVector PostLateral(-FMath::Sin(FMath::DegreesToRadians(SignYaw)) * 135.0,
                            FMath::Cos(FMath::DegreesToRadians(SignYaw)) * 135.0, 0.0);
                        const FVector PostLowering(0.0, 0.0, -120.0);
                        AddBox(TEXT("DemoHoldSignPostL_") + SignId, SignLocation + PostLateral + PostLowering,
                            FVector(0.12, 0.12, 2.45), 0.0f, HoldSignPost);
                        AddBox(TEXT("DemoHoldSignPostR_") + SignId, SignLocation - PostLateral + PostLowering,
                            FVector(0.12, 0.12, 2.45), 0.0f, HoldSignPost);
                        const double SignRadians = FMath::DegreesToRadians(SignYaw);
                        const FVector SignForward(FMath::Cos(SignRadians), FMath::Sin(SignRadians), 0.0);
                        const FVector SignFace(-FMath::Sin(SignRadians), FMath::Cos(SignRadians), 0.0);
                        auto AddLegendBar = [&](const TCHAR* Suffix, const FVector& Position, const FVector& Size) {
                            AddBox(TEXT("DemoHoldSignLegend_") + SignId + Suffix,
                                Position, Size, SignYaw, HoldSignLegend);
                        };
                        TMap<TCHAR, uint8> DigitMasks;
                        DigitMasks.Add('0', 0x3f); DigitMasks.Add('1', 0x06); DigitMasks.Add('2', 0x5b);
                        DigitMasks.Add('3', 0x4f); DigitMasks.Add('4', 0x66); DigitMasks.Add('5', 0x6d);
                        DigitMasks.Add('6', 0x7d); DigitMasks.Add('7', 0x07); DigitMasks.Add('8', 0x7f);
                        DigitMasks.Add('9', 0x6f);
                        for (int32 Digit = 0; Digit < HoldRunwayNumber.Len(); ++Digit) {
                            const TCHAR Character = HoldRunwayNumber[Digit];
                            const uint8* Mask = DigitMasks.Find(Character);
                            if (Mask == nullptr) continue;
                            const double DigitX = (Digit - (HoldRunwayNumber.Len() - 1) * 0.5) * 52.0;
                            const FVector DigitCenter = SignLocation + SignForward * DigitX + SignFace * 12.0;
                            const FVector SegmentCenters[] = {
                                FVector(0, 0, 25), FVector(0, 0, 0), FVector(0, 0, -25),
                                SignForward * -18.0 + FVector(0, 0, 12), SignForward * -18.0 - FVector(0, 0, 12),
                                SignForward * 18.0 + FVector(0, 0, 12), SignForward * 18.0 - FVector(0, 0, 12)};
                            const FVector SegmentSizes[] = {
                                FVector(0.38, 0.045, 0.045), FVector(0.38, 0.045, 0.045), FVector(0.38, 0.045, 0.045),
                                FVector(0.045, 0.045, 0.16), FVector(0.045, 0.045, 0.16),
                                FVector(0.045, 0.045, 0.16), FVector(0.045, 0.045, 0.16)};
                            const TCHAR* SegmentNames[] = {TEXT("T"), TEXT("M"), TEXT("B"), TEXT("LU"), TEXT("LL"), TEXT("RU"), TEXT("RL")};
                            for (int32 Segment = 0; Segment < 7; ++Segment) {
                                if ((*Mask & (1u << Segment)) == 0) continue;
                                AddLegendBar(*FString::Printf(TEXT("_%d_%s"), Digit, SegmentNames[Segment]),
                                    DigitCenter + SegmentCenters[Segment], SegmentSizes[Segment]);
                            }
                        }
                        break;
                    }
                }
                auto* StandSignBoard = CreateMaterial(FLinearColor(0.025f, 0.065f, 0.075f));
                auto* StandSignFrame = CreateMaterial(FLinearColor(0.14f, 0.17f, 0.17f));
                auto* ConeRubber = CreateMaterial(FLinearColor(0.025f, 0.028f, 0.030f));
                auto* ConeOrange = CreateMaterial(FLinearColor(0.85f, 0.115f, 0.015f));
                auto* ConeReflective = CreateMaterial(FLinearColor(0.72f, 0.76f, 0.72f));
                UStaticMesh* StandBaggageCartVariants[] = {
                    RampLabBaggageTrailerMesh, RampLabBaggageTrailerVariant1Mesh,
                    RampLabBaggageTrailerVariant2Mesh, RampLabBaggageTrailerVariant3Mesh};
                UStaticMesh* StandParkedTractorVariants[] = {
                    RampLabBaggageTractorVariant1Mesh.Get(), RampLabBaggageTractorVariant2Mesh.Get(),
                    RampLabBaggageTractorVariant3Mesh.Get()};
                UStaticMesh* StandParkedTrailerVariants[] = {
                    RampLabBaggageTrailerVariant1Mesh.Get(), RampLabBaggageTrailerVariant2Mesh.Get(),
                    RampLabBaggageTrailerVariant3Mesh.Get()};
                int32 StandBaggageCartIndex = 0;
                int32 StandEquipmentBayIndex = 0;
                int32 StandBeltLoaderCount = 0;
                auto GroundedAssetZ = [](UStaticMesh* Mesh) {
                    return Mesh == nullptr ? 0.0 : -Mesh->GetBoundingBox().Min.Z;
                };
                int32 ServiceWearVariant = 0;
                // Rubber left by repeated aircraft turns and straight stand
                // approaches. Two subtle, broken wheel tracks follow the
                // visual lead-in; they carry no route or collision meaning.
                struct FStandRubberBatch
                {
                    TArray<FVector> Vertices, Normals;
                    TArray<FVector2D> UVs;
                    TArray<int32> Triangles;
                };
                FStandRubberBatch StandRubber[2];
                FRandomStream StandRubberRandom(531027);

                // Simulator stand footprints define clearances and aircraft
                // placement, not painted perimeter markings. Render the
                // operational lead-in below without tracing the entire safety
                // polygon as a conspicuous white rectangle.
                for (const auto& Stand : Design.stands) {
                    if (Stand.footprint.empty()) continue;
                    airside::Point2d Center{};
                    double MaxY = Stand.footprint.front().y_m;
                    for (const auto& Point : Stand.footprint) { Center.x_m += Point.x_m; Center.y_m += Point.y_m; }
                    for (const auto& Point : Stand.footprint) MaxY = FMath::Max(MaxY, Point.y_m);
                    Center.x_m /= static_cast<double>(Stand.footprint.size());
                    Center.y_m /= static_cast<double>(Stand.footprint.size());
                    // Collisionless surface dressing sits just above the apron.
                    // It has no simulator identity and does not define routes.
                    if (ServiceWearMaterial != nullptr) {
                        constexpr double HalfSizeM = 22.0;
                        const double Z = OperationalLayerOffsetCm + 9.5;
                        TArray<FVector> Vertices = {
                            ToLocal({Center.x_m - HalfSizeM, Center.y_m + HalfSizeM}, Z),
                            ToLocal({Center.x_m + HalfSizeM, Center.y_m + HalfSizeM}, Z),
                            ToLocal({Center.x_m + HalfSizeM, Center.y_m - HalfSizeM}, Z),
                            ToLocal({Center.x_m - HalfSizeM, Center.y_m - HalfSizeM}, Z)};
                        const TArray<int32> Triangles = {0, 2, 1, 0, 3, 2};
                        const TArray<FVector> Normals = {FVector::UpVector, FVector::UpVector,
                            FVector::UpVector, FVector::UpVector};
                        const bool bMirror = (ServiceWearVariant++ % 2) != 0;
                        const float U0 = bMirror ? 1.0f : 0.0f;
                        const float U1 = 1.0f - U0;
                        const TArray<FVector2D> UVs = {FVector2D(U0, 0), FVector2D(U1, 0),
                            FVector2D(U1, 1), FVector2D(U0, 1)};
                        auto* Wear = NewObject<UProceduralMeshComponent>(this, *FString::Printf(
                            TEXT("DemoStandServiceWear_%s"), UTF8_TO_TCHAR(Stand.id.c_str())));
                        Wear->SetupAttachment(SceneRoot);
                        Wear->SetMobility(EComponentMobility::Static);
                        Wear->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Wear->SetCastShadow(false);
                        Wear->CreateMeshSection_LinearColor(0, Vertices, Triangles, Normals, UVs, {}, {}, false);
                        Wear->SetMaterial(0, ServiceWearMaterial);
                        Wear->RegisterComponent();
                        StaticGeometry.Add(Wear);
                    }
                    // Stand identifiers are fixed, collisionless gate signs
                    // at the lateral edge of each simulator-defined footprint.
                    const FVector SignBase = ToLocal({Center.x_m + 28.5, MaxY - 3.0}, 0.0);
                    AddBox(FString(TEXT("DemoStandSignBoard_")) + UTF8_TO_TCHAR(Stand.id.c_str()),
                        SignBase + FVector(0, 0, 105), FVector(1.65, 0.16, 0.75), 0.0f, StandSignBoard);
                    for (const double Side : {-1.0, 1.0})
                        AddBox(FString::Printf(TEXT("DemoStandSignPost_%s_%d"), UTF8_TO_TCHAR(Stand.id.c_str()),
                                static_cast<int32>(Side)),
                            SignBase + FVector(Side * 68.0, 0, 60), FVector(0.10, 0.10, 1.2),
                            0.0f, StandSignFrame);
                    for (const double Side : {-1.0, 1.0}) {
                        auto* Label = NewObject<UTextRenderComponent>(this, *FString::Printf(
                            TEXT("DemoStand_%s_Face_%d"), UTF8_TO_TCHAR(Stand.id.c_str()), static_cast<int32>(Side)));
                        Label->SetupAttachment(SceneRoot);
                        Label->SetText(FText::FromString(UTF8_TO_TCHAR(Stand.id.c_str())));
                        Label->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
                        Label->SetVerticalAlignment(EVerticalTextAligment::EVRTA_TextCenter);
                        Label->SetWorldSize(52.0f);
                        Label->SetTextRenderColor(FColor(240, 239, 222));
                        Label->SetWorldLocation(SignBase + FVector(0, Side * 10.0, 105));
                        Label->SetWorldRotation(FRotator(0.0f, Side < 0.0 ? 180.0f : 0.0f, 0.0f));
                        Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Label->RegisterComponent();
                        AirportMarkings.Add(Label);
                    }
                    // The approach bends into the stand centerline. Paired
                    // main-gear traces are short, tapered and intermittent
                    // so the concrete remains visible between deposits.
                    const double EntryBend = (ServiceWearVariant % 2 ? -1.0 : 1.0)
                        * StandRubberRandom.FRandRange(5.0f, 9.0f);
                    for (int32 Trace = 0; Trace < 72; ++Trace) {
                        const double Side = Trace % 2 ? -1.0 : 1.0;
                        const double Begin = StandRubberRandom.FRandRange(0.03f, 0.89f);
                        const double End = FMath::Min(0.99, Begin + StandRubberRandom.FRandRange(0.025f, 0.13f));
                        const double Offset = Side * StandRubberRandom.FRandRange(2.5f, 4.2f);
                        const double Width = StandRubberRandom.FRandRange(0.035f, 0.13f);
                        auto& Batch = StandRubber[Trace % 4 == 0 ? 1 : 0];
                        const int32 First = Batch.Vertices.Num();
                        constexpr int32 Steps = 5;
                        for (int32 Step = 0; Step <= Steps; ++Step) {
                            const double T = static_cast<double>(Step) / Steps;
                            const double Along = FMath::Lerp(Begin, End, T);
                            const double X = Center.x_m + EntryBend * FMath::Square(1.0 - Along) + Offset;
                            const double Y = 180.0 + 65.0 * Along;
                            const double HalfWidth = Width * 0.5 * FMath::Max(0.02, FMath::Sin(T * UE_PI));
                            for (const double Edge : {-1.0, 1.0}) {
                                Batch.Vertices.Add(ToLocal({X + Edge * HalfWidth, Y}, OperationalLayerOffsetCm + 10.2));
                                Batch.Normals.Add(FVector::UpVector);
                                Batch.UVs.Add(FVector2D(T, Edge > 0.0 ? 1.0 : 0.0));
                            }
                            if (Step > 0) {
                                const int32 I = First + (Step - 1) * 2;
                                Batch.Triangles.Append({I, I + 1, I + 2, I + 1, I + 3, I + 2});
                            }
                        }
                    }
                    AddLocalSegment(FString(TEXT("DemoStandLeadIn_")) + UTF8_TO_TCHAR(Stand.id.c_str()),
                        {Center.x_m, 180.0}, {Center.x_m, 245.0}, 0.35, TaxiMarking, 30.0);
                    AddLocalSegment(FString(TEXT("DemoStandStopBar_")) + UTF8_TO_TCHAR(Stand.id.c_str()),
                        {Center.x_m - 1.8, 245.0}, {Center.x_m + 1.8, 245.0},
                        0.25, TaxiMarking, 30.0);

                    // Stand-edge dressing only. These cones have no collision or simulator identity.
                    TArray<FVector> ConePositions;
                    for (const double Side : {-1.0, 1.0}) {
                        for (const double Along : {4.0, 15.0}) {
                            ConePositions.Add(ToLocal({Center.x_m + Side * 26.1, MaxY - Along},
                                OperationalLayerOffsetCm + 10.0));
                        }
                    }
                    StaticGeometry.Add(CreateStandCones(this, SceneRoot,
                        FName(*FString::Printf(TEXT("DemoStandSafetyCones_%s"), UTF8_TO_TCHAR(Stand.id.c_str()))),
                        ConePositions, ConeRubber, ConeOrange, ConeReflective));
                    // Painted identifiers and short safety lines identify the
                    // stand from the apron without depicting its clearance
                    // polygon as an operational boundary.
                    const double NumberX = Center.x_m + 6.0;
                    const double NumberY = 225.0;
                    AddLocalSegment(TEXT("DemoStandNumberPanel"), {NumberX, NumberY - 2.4},
                        {NumberX, NumberY + 2.4}, 4.2, StandNumberBacking, 11.0, 0.01);
                    auto* GroundNumber = NewObject<UTextRenderComponent>(this, *FString::Printf(
                        TEXT("DemoGroundStand_%s"), UTF8_TO_TCHAR(Stand.id.c_str())));
                    GroundNumber->SetupAttachment(SceneRoot);
                    GroundNumber->SetText(FText::FromString(UTF8_TO_TCHAR(Stand.id.c_str())));
                    GroundNumber->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
                    GroundNumber->SetVerticalAlignment(EVerticalTextAligment::EVRTA_TextCenter);
                    GroundNumber->SetWorldSize(180.0f);
                    GroundNumber->SetTextRenderColor(FColor(235, 187, 47));
                    GroundNumber->SetWorldLocation(ToLocal({NumberX, NumberY}, OperationalLayerOffsetCm + 13.0));
                    GroundNumber->SetWorldRotation(FRotator(90.0f, 90.0f, 0.0f));
                    GroundNumber->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    GroundNumber->RegisterComponent();
                    AirportMarkings.Add(GroundNumber);
                    for (const double Side : {-1.0, 1.0}) {
                        const double SideX = Center.x_m + Side * 25.5;
                        AddLocalSegment(TEXT("DemoStandSafetySide"), {SideX, MaxY - 17.0},
                            {SideX, MaxY - 3.0}, 0.20, StandSafetyPaint, 11.0, 0.01);
                        AddLocalSegment(TEXT("DemoStandSafetyReturn"), {SideX, MaxY - 3.0},
                            {SideX - Side * 3.0, MaxY - 3.0}, 0.20, StandSafetyPaint, 11.0, 0.01);
                    }

                    // Static baggage-cart staging props sit outside the exact
                    // simulator stand polygon on the apron's terminal side.
                    // They have no collision and are not simulator entities.
                    // Vary the project-owned trailer body across the five bays
                    // so this reads as equipment storage rather than copied
                    // active traffic.
                    UStaticMesh* CartMesh = StandBaggageCartVariants[
                        static_cast<uint32>(StandBaggageCartIndex) % UE_ARRAY_COUNT(StandBaggageCartVariants)];
                    if (CartMesh != nullptr) {
                        const FVector CartLocation = ToLocal({Center.x_m, MaxY + 9.0}, GroundedAssetZ(CartMesh));
                        AddStaticAsset(FString(TEXT("DemoStaticStandBaggageCart_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            CartMesh, CartLocation, FVector::OneVector);
                        ++StandBaggageCartIndex;
                    }

                    // A parked CC0 GPU accompanies each simulator-defined
                    // stand. Keep it beyond the polygon on the apron side;
                    // this is static scenery and does not imply a service
                    // assignment, electrical connection, or simulator actor.
                    if (Cc0GroundPowerUnitMesh != nullptr) {
                        const airside::Point2d GpuPosition{Center.x_m - 17.0, MaxY + 8.0};
                        AddStaticAsset(FString(TEXT("DemoStaticStandGroundPowerUnit_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            Cc0GroundPowerUnitMesh,
                            ToLocal(GpuPosition, GroundedAssetZ(Cc0GroundPowerUnitMesh)),
                            FVector::OneVector);
                    }

                    // Stage original belt loaders beside alternating stand
                    // support bays so the apron contains a second equipment
                    // class as static, collisionless scenery. They never
                    // represent an assigned service or simulator vehicle.
                    if (RampLabBeltLoaderMesh != nullptr && StandBaggageCartIndex % 2 == 0) {
                        const double LoaderX = Center.x_m - 41.0;
                        const double LoaderBayStartY = MaxY + 7.0;
                        const double LoaderBayEndY = LoaderBayStartY + 12.0;
                        for (const double Side : {-2.0, 2.0}) {
                            AddLocalSegment(FString::Printf(TEXT("DemoStandBeltLoaderBay_%s_%s"),
                                    UTF8_TO_TCHAR(Stand.id.c_str()), Side < 0.0 ? TEXT("L") : TEXT("R")),
                                {LoaderX + Side, LoaderBayStartY}, {LoaderX + Side, LoaderBayEndY},
                                0.12, Marking, 28.0);
                        }
                        AddLocalSegment(FString(TEXT("DemoStandBeltLoaderBayStop_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            {LoaderX - 2.0, LoaderBayEndY}, {LoaderX + 2.0, LoaderBayEndY},
                            0.12, TaxiMarking, 28.0);
                        AddStaticAsset(FString(TEXT("DemoStaticStandBeltLoader_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            RampLabBeltLoaderMesh,
                            ToLocal({LoaderX, LoaderBayStartY + 1.0},
                                GroundedAssetZ(RampLabBeltLoaderMesh)),
                            FVector::OneVector, 90.0f);
                        ++StandBeltLoaderCount;
                    }

                    // Separate holding bays keep parked baggage trains inside
                    // the authored apron, outside the stand footprints, and
                    // clear of the simulator service-road centerlines.
                    // These are collisionless static props, never simulator
                    // entities, assignments, or active service vehicles.
                    const int32 Variant = StandEquipmentBayIndex % UE_ARRAY_COUNT(StandParkedTractorVariants);
                    UStaticMesh* ParkedTractor = StandParkedTractorVariants[Variant];
                    UStaticMesh* FirstParkedTrailer = StandParkedTrailerVariants[Variant];
                    UStaticMesh* SecondParkedTrailer = StandParkedTrailerVariants[(Variant + 1)
                        % UE_ARRAY_COUNT(StandParkedTrailerVariants)];
                    if (ParkedTractor != nullptr && FirstParkedTrailer != nullptr
                        && SecondParkedTrailer != nullptr) {
                        constexpr double HoldingBayOffsetX = 70.0;
                        const double BayStartY = MaxY + 2.0;
                        const double BayEndY = BayStartY + 22.0;
                        for (const double Side : {-2.8, 2.8}) {
                            AddLocalSegment(FString::Printf(TEXT("DemoStandEquipmentBay_%s_%s"),
                                    UTF8_TO_TCHAR(Stand.id.c_str()), Side < 0.0 ? TEXT("L") : TEXT("R")),
                                {Center.x_m + HoldingBayOffsetX + Side, BayStartY},
                                {Center.x_m + HoldingBayOffsetX + Side, BayEndY},
                                0.14, Marking, 28.0);
                        }
                        AddLocalSegment(FString(TEXT("DemoStandEquipmentBayStop_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            {Center.x_m + HoldingBayOffsetX - 2.8, BayEndY},
                            {Center.x_m + HoldingBayOffsetX + 2.8, BayEndY},
                            0.14, TaxiMarking, 28.0);
                        const airside::Point2d TractorPosition{
                            Center.x_m + HoldingBayOffsetX, BayStartY + 1.5};
                        AddStaticAsset(FString(TEXT("DemoStaticStandParkedBaggageTractor_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            ParkedTractor,
                            ToLocal(TractorPosition, GroundedAssetZ(ParkedTractor)),
                            FVector::OneVector, -90.0f);
                        AddStaticAsset(FString(TEXT("DemoStaticStandParkedBaggageTrailerA_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            FirstParkedTrailer,
                            ToLocal({TractorPosition.x_m, TractorPosition.y_m + 3.7},
                                GroundedAssetZ(FirstParkedTrailer)),
                            FVector::OneVector, -90.0f);
                        AddStaticAsset(FString(TEXT("DemoStaticStandParkedBaggageTrailerB_"))
                                + UTF8_TO_TCHAR(Stand.id.c_str()),
                            SecondParkedTrailer,
                            ToLocal({TractorPosition.x_m, TractorPosition.y_m + 7.7},
                                GroundedAssetZ(SecondParkedTrailer)),
                            FVector::OneVector, -90.0f);
                        ++StandEquipmentBayIndex;
                    }
                }
                const FLinearColor StandRubberColors[] = {
                    FLinearColor(0.135f, 0.143f, 0.150f),
                    FLinearColor(0.110f, 0.118f, 0.125f)
                };
                for (int32 Index = 0; Index < UE_ARRAY_COUNT(StandRubber); ++Index) {
                    auto& Batch = StandRubber[Index];
                    if (Batch.Vertices.IsEmpty()) continue;
                    auto* Rubber = NewObject<UProceduralMeshComponent>(this,
                        *FString::Printf(TEXT("DemoStandRubber_%d"), Index));
                    Rubber->SetupAttachment(SceneRoot);
                    Rubber->SetMobility(EComponentMobility::Static);
                    Rubber->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Rubber->SetCastShadow(false);
                    Rubber->CreateMeshSection(0, Batch.Vertices, Batch.Triangles, Batch.Normals, Batch.UVs, {}, {}, false);
                    Rubber->SetMaterial(0, CreateMaterial(StandRubberColors[Index]));
                    Rubber->RegisterComponent();
                    StaticGeometry.Add(Rubber);
                }
                // Visual-only apron service lane behind the stand footprints.
                // Broken edges and directional arrows make the broad concrete
                // legible at overview distance. The paint has no routing or
                // simulator identity and stays clear of the aircraft lead-ins.
                for (double X = -490.0; X < 482.0; X += 12.0) {
                    for (const double Y : {304.0, 315.0}) {
                        AddLocalSegment(TEXT("DemoApronServiceLaneEdge"),
                            {X, Y}, {X + 6.0, Y}, 0.28, Marking, 30.0, 0.01);
                    }
                }
                for (double X = -460.0; X <= 460.0; X += 100.0) {
                    AddLocalSegment(TEXT("DemoApronServiceArrowStem"),
                        {X - 2.5, 309.5}, {X + 1.5, 309.5}, 0.34, Marking, 30.0, 0.01);
                    AddLocalSegment(TEXT("DemoApronServiceArrowLeft"),
                        {X + 1.5, 309.5}, {X + 0.1, 311.0}, 0.34, Marking, 30.0, 0.01);
                    AddLocalSegment(TEXT("DemoApronServiceArrowRight"),
                        {X + 1.5, 309.5}, {X + 0.1, 308.0}, 0.34, Marking, 30.0, 0.01);
                }
                // Place collisionless equipment storage between adjacent
                // stands. The clearance check excludes every authored road
                // centerline, including aircraft taxi paths. These parked
                // assets have no simulator identity or task assignment.
                TArray<FVector2D> StandCenters;
                for (const auto& Stand : Design.stands) {
                    if (Stand.footprint.size() < 3) continue;
                    FVector2D Center = FVector2D::ZeroVector;
                    for (const auto& Point : Stand.footprint) Center += FVector2D(Point.x_m, Point.y_m);
                    StandCenters.Add(Center / static_cast<double>(Stand.footprint.size()));
                }
                StandCenters.Sort([](const FVector2D& A, const FVector2D& B) { return A.X < B.X; });
                int32 InterstandBayCount = 0;
                for (int32 Index = 1; Index < StandCenters.Num(); ++Index) {
                    const FVector2D A = StandCenters[Index - 1], B = StandCenters[Index];
                    if (B.X - A.X < 100.0) continue;
                    const FVector2D Center = (A + B) * 0.5;
                    bool bClear = true;
                    for (const auto& Road : Snapshot->roads) {
                        std::vector<airside::Point2d> Points = Road.centerline;
                        if (Points.size() < 2) {
                            const auto From = std::ranges::find(Snapshot->road_nodes, Road.source, &airside::RoadNodeSnapshot::id);
                            const auto To = std::ranges::find(Snapshot->road_nodes, Road.destination, &airside::RoadNodeSnapshot::id);
                            if (From == Snapshot->road_nodes.end() || To == Snapshot->road_nodes.end()) continue;
                            Points = {From->position_m, To->position_m};
                        }
                        for (std::size_t Segment = 1; Segment < Points.size(); ++Segment) {
                            const auto P = Points[Segment - 1], Q = Points[Segment];
                            const double DX = Q.x_m - P.x_m, DY = Q.y_m - P.y_m;
                            const double LengthSquared = DX * DX + DY * DY;
                            const double T = LengthSquared > 1e-6 ? FMath::Clamp(
                                ((Center.X - P.x_m) * DX + (Center.Y - P.y_m) * DY) / LengthSquared, 0.0, 1.0) : 0.0;
                            const double DistanceSquared = FMath::Square(Center.X - P.x_m - T * DX)
                                + FMath::Square(Center.Y - P.y_m - T * DY);
                            if (DistanceSquared < FMath::Square(18.0 + Road.width_m * 0.5)) bClear = false;
                        }
                    }
                    if (!bClear) continue;
                    for (const double Side : {-1.0, 1.0}) {
                        AddLocalSegment(TEXT("DemoInterstandBayEdge"),
                            {Center.X + Side * 14.0, Center.Y - 9.0},
                            {Center.X + Side * 14.0, Center.Y + 9.0}, 0.14, Marking);
                    }
                    AddLocalSegment(TEXT("DemoInterstandBayStop"), {Center.X - 14.0, Center.Y + 9.0},
                        {Center.X + 14.0, Center.Y + 9.0}, 0.18, TaxiMarking);
                    for (int32 Hatch = 0; Hatch < 7; ++Hatch) {
                        const double X = Center.X - 13.0 + Hatch * 4.0;
                        AddLocalSegment(TEXT("DemoInterstandBayHatch"), {X, Center.Y + 9.5},
                            {X + 1.5, Center.Y + 11.0}, 0.12, TaxiMarking);
                    }
                    UStaticMesh* Equipment[] = {
                        Index % 2 ? RampLabFuelServiceTruckMesh.Get() : RampLabPushbackTractorMesh.Get(),
                        RampLabBeltLoaderMesh.Get(), Cc0GroundPowerUnitMesh.Get()};
                    for (int32 Slot = 0; Slot < UE_ARRAY_COUNT(Equipment); ++Slot) {
                        UStaticMesh* Mesh = Equipment[Slot];
                        if (Mesh == nullptr) continue;
                        AddStaticAsset(FString::Printf(TEXT("DemoStaticInterstandEquipment_%d_%d"), Index, Slot),
                            Mesh, ToLocal({Center.X + (Slot - 1) * 8.0, Center.Y}, GroundedAssetZ(Mesh)),
                            FVector::OneVector, -90.0f);
                    }
                    ++InterstandBayCount;
                }
                // Remote equipment holding courts occupy the unused apron strip
                // between the taxi connectors and the stands. The conservative
                // clearance radius includes the entire court and its markings.
                // These parked meshes have no simulator identity or collision.
                int32 RemoteCourtCount = 0;
                if (ApronRegion != Design.regions.end() && ApronRegion->footprint.size() == 4) {
                    double MinX = ApronRegion->footprint.front().x_m, MaxX = MinX;
                    double MinY = ApronRegion->footprint.front().y_m, MaxY = MinY;
                    for (const auto& P : ApronRegion->footprint) {
                        MinX = FMath::Min(MinX, P.x_m); MaxX = FMath::Max(MaxX, P.x_m);
                        MinY = FMath::Min(MinY, P.y_m); MaxY = FMath::Max(MaxY, P.y_m);
                    }
                    bool bRectangular = true;
                    for (const auto& P : ApronRegion->footprint) {
                        bRectangular &= (FMath::IsNearlyEqual(P.x_m, MinX) || FMath::IsNearlyEqual(P.x_m, MaxX))
                            && (FMath::IsNearlyEqual(P.y_m, MinY) || FMath::IsNearlyEqual(P.y_m, MaxY));
                    }
                    for (int32 Index = 1; bRectangular && Index < StandCenters.Num(); ++Index) {
                        const FVector2D A = StandCenters[Index - 1], B = StandCenters[Index];
                        if (B.X - A.X < 100.0) continue;
                        // The interstand courts also provide remote storage for
                        // different airframe classes. The full clearance check
                        // below keeps these static displays away from routes
                        // and stands. Equipment remains in the separate courts.
                        UStaticMesh* StoredAircraft = Index == 1 ? StaticDisplayRegionalJetMesh.Get()
                            : Index == 2 ? StaticDisplayBusinessJetMesh.Get()
                            : Index == 3 ? StaticDisplayTurbopropMesh.Get()
                            : Index == 4 ? StaticDisplayRegionalJetMesh.Get() : nullptr;
                        bool bAircraftStorage = StoredAircraft != nullptr;
                        if (bAircraftStorage) {
                            const FBox Bounds = StoredAircraft->GetBoundingBox();
                            const double XExtent = FMath::Max(FMath::Abs(Bounds.Min.X), FMath::Abs(Bounds.Max.X));
                            const double YExtent = FMath::Max(FMath::Abs(Bounds.Min.Y), FMath::Abs(Bounds.Max.Y));
                            bAircraftStorage = FMath::Sqrt(XExtent * XExtent + YExtent * YExtent) < 3400.0;
                        }
                        const FVector2D Center((A.X + B.X) * 0.5, MinY + (bAircraftStorage ? 35.0 : 25.0));
                        const double HalfX = bAircraftStorage ? 30.0 : 18.0;
                        const double HalfY = bAircraftStorage ? 34.0 : 12.0;
                        const double Radius = bAircraftStorage ? 34.0 : 22.0;
                        if (Center.X - HalfX < MinX || Center.X + HalfX > MaxX
                            || Center.Y - HalfY < MinY || Center.Y + HalfY > MaxY) continue;
                        bool bClear = true;
                        for (const auto& Stand : Design.stands) {
                            if (Stand.footprint.empty()) continue;
                            double SX = Stand.footprint.front().x_m, EX = SX;
                            double SY = Stand.footprint.front().y_m, EY = SY;
                            for (const auto& P : Stand.footprint) {
                                SX = FMath::Min(SX, P.x_m); EX = FMath::Max(EX, P.x_m);
                                SY = FMath::Min(SY, P.y_m); EY = FMath::Max(EY, P.y_m);
                            }
                            const double DX = Center.X - FMath::Clamp(Center.X, SX, EX);
                            const double DY = Center.Y - FMath::Clamp(Center.Y, SY, EY);
                            if (DX * DX + DY * DY < FMath::Square(Radius + 8.0)) bClear = false;
                        }
                        for (const auto& Road : Snapshot->roads) {
                            std::vector<airside::Point2d> Points = Road.centerline;
                            if (Points.size() < 2) {
                                const auto From = std::ranges::find(Snapshot->road_nodes, Road.source, &airside::RoadNodeSnapshot::id);
                                const auto To = std::ranges::find(Snapshot->road_nodes, Road.destination, &airside::RoadNodeSnapshot::id);
                                if (From == Snapshot->road_nodes.end() || To == Snapshot->road_nodes.end()) {
                                    bClear = false;
                                    continue;
                                }
                                Points = {From->position_m, To->position_m};
                            }
                            for (std::size_t Segment = 1; Segment < Points.size(); ++Segment) {
                                const auto P = Points[Segment - 1], Q = Points[Segment];
                                const double DX = Q.x_m - P.x_m, DY = Q.y_m - P.y_m;
                                const double LengthSquared = DX * DX + DY * DY;
                                const double T = LengthSquared > 1e-6 ? FMath::Clamp(
                                    ((Center.X - P.x_m) * DX + (Center.Y - P.y_m) * DY) / LengthSquared, 0.0, 1.0) : 0.0;
                                const double DistanceSquared = FMath::Square(Center.X - P.x_m - T * DX)
                                    + FMath::Square(Center.Y - P.y_m - T * DY);
                                if (DistanceSquared < FMath::Square(Radius + Road.width_m * 0.5 + 18.0)) bClear = false;
                            }
                        }
                        if (!bClear) continue;
                        if (bAircraftStorage) {
                            // The marked storage bay has no simulator identity or collision.
                            // Its entire airframe clearance circle was checked above.
                            for (const double Side : {-1.0, 1.0}) {
                                AddLocalSegment(TEXT("DemoRemoteAircraftStorageSide"),
                                    {Center.X + Side * 26.0, Center.Y - 30.0},
                                    {Center.X + Side * 26.0, Center.Y + 26.0}, 0.16, Marking);
                            }
                            AddLocalSegment(TEXT("DemoRemoteAircraftStorageStop"),
                                {Center.X - 26.0, Center.Y + 26.0},
                                {Center.X + 26.0, Center.Y + 26.0}, 0.22, TaxiMarking);
                            AddStaticAsset(FString::Printf(TEXT("DemoRemoteStoredAircraft_%d"), Index),
                                StoredAircraft, ToLocal({Center.X, Center.Y},
                                    -StoredAircraft->GetBoundingBox().Min.Z + 8.0),
                                FVector::OneVector, 0.0f);
                            continue;
                        }
                        for (const double Side : {-1.0, 1.0}) {
                            AddLocalSegment(TEXT("DemoRemoteCourtBoundary"),
                                {Center.X + Side * HalfX, Center.Y - HalfY},
                                {Center.X + Side * HalfX, Center.Y + HalfY}, 0.16, Marking);
                            AddLocalSegment(TEXT("DemoRemoteCourtBoundary"),
                                {Center.X - HalfX, Center.Y + Side * HalfY},
                                {Center.X + HalfX, Center.Y + Side * HalfY}, 0.16, Marking);
                        }
                        for (int32 Divider = 0; Divider < 3; ++Divider) {
                            const double X = Center.X - 8.0 + Divider * 8.0;
                            AddLocalSegment(TEXT("DemoRemoteCourtBayDivider"),
                                {X, Center.Y - HalfY}, {X, Center.Y + HalfY}, 0.13, Marking);
                        }
                        for (int32 Lane = 0; Lane < 2; ++Lane) {
                            const int32 Variant = (Index + Lane) % UE_ARRAY_COUNT(StandParkedTractorVariants);
                            UStaticMesh* Tractor = StandParkedTractorVariants[Variant];
                            UStaticMesh* Trailer = StandParkedTrailerVariants[Variant];
                            UStaticMesh* TrailerB = StandParkedTrailerVariants[(Variant + 1) % UE_ARRAY_COUNT(StandParkedTrailerVariants)];
                            const double X = Center.X - 13.0 + Lane * 8.0;
                            for (int32 Part = 0; Part < 3; ++Part) {
                                UStaticMesh* Mesh = Part == 0 ? Tractor : (Part == 1 ? Trailer : TrailerB);
                                if (Mesh == nullptr) continue;
                                AddStaticAsset(FString::Printf(TEXT("DemoRemoteCourtTrain_%d_%d_%d"), Index, Lane, Part),
                                    Mesh, ToLocal({X, Center.Y - 8.0 + Part * 4.0}, GroundedAssetZ(Mesh)),
                                    FVector::OneVector, -90.0f);
                            }
                        }
                        UStaticMesh* OtherEquipment[] = {RampLabBeltLoaderMesh.Get(),
                            Index % 2 ? RampLabFuelServiceTruckMesh.Get() : RampLabPushbackTractorMesh.Get()};
                        for (int32 Slot = 0; Slot < UE_ARRAY_COUNT(OtherEquipment); ++Slot) {
                            UStaticMesh* Mesh = OtherEquipment[Slot];
                            if (Mesh == nullptr) continue;
                            AddStaticAsset(FString::Printf(TEXT("DemoRemoteCourtService_%d_%d"), Index, Slot),
                                Mesh, ToLocal({Center.X + 3.0 + Slot * 10.0, Center.Y}, GroundedAssetZ(Mesh)),
                                FVector::OneVector, -90.0f);
                        }
                        ++RemoteCourtCount;
                    }
                }
                UE_LOG(LogRampLab, Display,
                    TEXT("GOAL53_REMOTE_EQUIPMENT_COURTS count=%d static=true collision=false simulator_entity=false"), RemoteCourtCount);
                UE_LOG(LogRampLab, Display,
                    TEXT("GOAL53_INTERSTAND_STORAGE bays=%d static=true collision=false simulator_entity=false"), InterstandBayCount);
                UE_LOG(LogRampLab, Display,
                    TEXT("Synthetic stand equipment dressing: parked_baggage_trains=%d parked_belt_loaders=%d static=true collision=false; no simulator entities added"),
                    StandEquipmentBayIndex, StandBeltLoaderCount);
                int32 FuelStorageTankCount = 0;
                for (const auto& Area : Design.support_areas) {
                    if (Area.footprint.empty()) continue;
                    const FString Id = UTF8_TO_TCHAR(Area.id.c_str());
                    const FVector2D Center = AddFootprint(TEXT("DemoSupportPad_") + Id, Area.footprint, Apron, 16.0);
                    const auto Bounds = [&Area]() {
                        double MinX = Area.footprint.front().x_m, MaxX = MinX, MinY = Area.footprint.front().y_m, MaxY = MinY;
                        for (const auto& Point : Area.footprint) { MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m); MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m); }
                        return FVector2D(MaxX - MinX, MaxY - MinY);
                    }();
                    const FVector Location(Center.X * 100.0, -Center.Y * 100.0, 500.0);
                    if (Area.kind == "gse_depot" && RampLabBaggageTractorMesh != nullptr
                        && RampLabBaggageTrailerMesh != nullptr && Cc0GroundPowerUnitMesh != nullptr) {
                        // These project-owned tractor-and-dolly models are parked
                        // inside the simulator-authored depot footprint. They are
                        // static scenery only and never enter the entity roster.
                        double DepotMinX = Area.footprint.front().x_m;
                        double DepotMaxX = DepotMinX;
                        double DepotMinY = Area.footprint.front().y_m;
                        double DepotMaxY = DepotMinY;
                        for (const auto& Point : Area.footprint) {
                            DepotMinX = FMath::Min(DepotMinX, Point.x_m);
                            DepotMaxX = FMath::Max(DepotMaxX, Point.x_m);
                            DepotMinY = FMath::Min(DepotMinY, Point.y_m);
                            DepotMaxY = FMath::Max(DepotMaxY, Point.y_m);
                        }
                        const auto GroundedZ = [](UStaticMesh* Mesh) {
                            return Mesh != nullptr ? -Mesh->GetBoundingBox().Min.Z + 3.0 : 3.0;
                        };
                        UStaticMesh* TrailerVariants[] = {
                            RampLabBaggageTrailerVariant1Mesh.Get(),
                            RampLabBaggageTrailerVariant2Mesh.Get(),
                            RampLabBaggageTrailerVariant3Mesh.Get()};
                        UStaticMesh* TractorVariants[] = {
                            RampLabBaggageTractorVariant1Mesh.Get(),
                            RampLabBaggageTractorVariant2Mesh.Get(),
                            RampLabBaggageTractorVariant3Mesh.Get()};
                        int32 TrailerTrainIndex = 0;
                        // Distribute the authored trains across the available
                        // footprint width and leave a clear outside margin.
                        // These are static scenery placements, not simulator GSE.
                        const double DepotHalfWidth = (DepotMaxX - DepotMinX) * 0.5;
                        const double TrainHalfSpan = FMath::Min(35.0, DepotHalfWidth - 8.0);
                        const TArray<double> TrainOffsets = {
                            -TrainHalfSpan, -TrainHalfSpan / 3.0,
                            TrainHalfSpan / 3.0, TrainHalfSpan};
                        auto AddParkedBaggageTrain = [&](double OffsetX, double TractorY) {
                            const airside::Point2d TractorPosition{Center.X + OffsetX, TractorY};
                            if (TrailerTrainIndex == 0 && TevyStaticBaggageTrainMesh != nullptr) {
                                // Source-authored CC0 tractor, three carts, loaded cargo and
                                // individual wheel geometry, flattened only for this parked
                                // scenery instance. The operational train remains articulated
                                // and snapshot-driven in the viewer adapter.
                                AddStaticAsset(TEXT("DemoTevyStaticBaggageTrain"), TevyStaticBaggageTrainMesh,
                                    ToLocal(TractorPosition, GroundedZ(TevyStaticBaggageTrainMesh)),
                                    FVector::OneVector, -90.0f);
                                // The parked display is scenery, so pin it to the
                                // source LOD2. The live snapshot-driven train keeps
                                // its independent automatic LOD selection.
                                if (StaticGeometry.Num() > 0) {
                                    if (auto* StaticTrainComponent = Cast<UStaticMeshComponent>(StaticGeometry.Last()))
                                        StaticTrainComponent->SetForcedLodModel(3);
                                }
                            } else {
                                UStaticMesh* TractorMesh = TractorVariants[TrailerTrainIndex % UE_ARRAY_COUNT(TractorVariants)];
                                if (TractorMesh == nullptr) TractorMesh = RampLabBaggageTractorMesh;
                                AddStaticAsset(FString::Printf(TEXT("DemoRampLabParkedBaggageTractor_%02d"), TrailerTrainIndex + 1), TractorMesh,
                                    ToLocal(TractorPosition, GroundedZ(TractorMesh)),
                                    FVector::OneVector, -90.0f);
                                for (int32 Cart = 0; Cart < 3; ++Cart) {
                                    UStaticMesh* TrailerMesh = TrailerVariants[(Cart + TrailerTrainIndex) % UE_ARRAY_COUNT(TrailerVariants)];
                                    if (TrailerMesh == nullptr) TrailerMesh = RampLabBaggageTrailerMesh;
                                    AddStaticAsset(FString::Printf(TEXT("DemoRampLabParkedBaggageTrailer_V%d"),
                                            (Cart + TrailerTrainIndex) % UE_ARRAY_COUNT(TrailerVariants)), TrailerMesh,
                                        ToLocal({TractorPosition.x_m, TractorPosition.y_m + 3.25 + Cart * 4.0},
                                            GroundedZ(TrailerMesh)),
                                        FVector::OneVector, -90.0f);
                                }
                            }
                            const double BayHalfWidth = 2.75;
                            const double BayStartY = TractorPosition.y_m - 2.5;
                            const double BayEndY = FMath::Min(TractorPosition.y_m + 17.0, DepotMaxY - 3.0);
                            for (const double Side : {-BayHalfWidth, BayHalfWidth}) {
                                AddLocalSegment(FString::Printf(TEXT("DemoGseDepotTrainBaySide_%02d"), TrailerTrainIndex + 1),
                                    {TractorPosition.x_m + Side, BayStartY},
                                    {TractorPosition.x_m + Side, BayEndY}, 0.14, Marking, 17.0, 0.02);
                            }
                            AddLocalSegment(FString::Printf(TEXT("DemoGseDepotTrainBayEnd_%02d"), TrailerTrainIndex + 1),
                                {TractorPosition.x_m - BayHalfWidth, BayEndY},
                                {TractorPosition.x_m + BayHalfWidth, BayEndY}, 0.14, TaxiMarking, 17.0, 0.02);
                            ++TrailerTrainIndex;
                        };
                        for (const double OffsetX : TrainOffsets)
                            AddParkedBaggageTrain(OffsetX, DepotMinY + 8.0);

                        // The existing 90 x 60 m synthetic depot has a clear
                        // second parking row between the first baggage trains
                        // and the separately parked utility equipment. These
                        // extra trains remain static scenery inside that same
                        // authored footprint.
                        const double SecondRowY = DepotMinY + 24.0;
                        if (SecondRowY + 17.0 <= DepotMaxY - 3.0) {
                            AddParkedBaggageTrain(-TrainHalfSpan, SecondRowY);
                            AddParkedBaggageTrain(TrainHalfSpan, SecondRowY);
                        }
                        for (int32 Gpu = 0; Gpu < 2; ++Gpu) {
                            AddStaticAsset(TEXT("DemoCC0ParkedGroundPowerUnit"), Cc0GroundPowerUnitMesh,
                                ToLocal({Center.X + (Gpu == 0 ? -22.0 : 22.0), DepotMinY + 18.0},
                                    GroundedZ(Cc0GroundPowerUnitMesh)),
                                FVector::OneVector);
                        }
                        if (Gpl2GoldhofertPushbackMesh != nullptr) {
                            // The AC3D source and its FBX conversion are Y-up.
                            // Roll the imported static mesh so its source
                            // height maps to Unreal Z, then ground it from the
                            // rotated local bounds rather than the unrotated Z
                            // extent (which is the tug's track width).
                            const FRotator TugRotation(0.0f, 90.0f, 90.0f);
                            const FBox TugBounds = Gpl2GoldhofertPushbackMesh->GetBoundingBox();
                            float TugMinimumWorldZ = TNumericLimits<float>::Max();
                            for (int32 CornerIndex = 0; CornerIndex < 8; ++CornerIndex) {
                                const FVector Corner(
                                    (CornerIndex & 1) ? TugBounds.Max.X : TugBounds.Min.X,
                                    (CornerIndex & 2) ? TugBounds.Max.Y : TugBounds.Min.Y,
                                    (CornerIndex & 4) ? TugBounds.Max.Z : TugBounds.Min.Z);
                                TugMinimumWorldZ = FMath::Min(TugMinimumWorldZ,
                                    TugRotation.RotateVector(Corner).Z);
                            }
                            AddStaticAsset(TEXT("DemoGPL2ParkedGoldhofertPushback"), Gpl2GoldhofertPushbackMesh,
                                ToLocal({Center.X + 26.0, DepotMinY + 12.0}, -TugMinimumWorldZ + 3.0f),
                                FVector::OneVector, TugRotation.Yaw, TugRotation.Roll);
                        }
                        if (RampLabBeltLoaderMesh != nullptr) {
                            AddStaticAsset(TEXT("DemoRampLabParkedBeltLoader"), RampLabBeltLoaderMesh,
                                ToLocal({Center.X - 29.0, DepotMinY + 14.0}, GroundedZ(RampLabBeltLoaderMesh)),
                                FVector::OneVector, -90.0f);
                        }
                        if (Gpl2CateringTruckMesh != nullptr) {
                            AddStaticAsset(TEXT("DemoGPL2ParkedCateringTruck"), Gpl2CateringTruckMesh,
                                ToLocal({Center.X - 29.0, DepotMinY + 46.0}), FVector::OneVector);
                        }
                        if (Gpl2BaggageCartTrainMesh != nullptr) {
                            AddStaticAsset(TEXT("DemoGPL2ParkedBaggageCartTrain"), Gpl2BaggageCartTrainMesh,
                                ToLocal({Center.X, DepotMinY + 44.0}), FVector::OneVector);
                        }
                        if (GseDepotCanopyMesh != nullptr) {
                            // Open-sided static shelter occupies only the back
                            // edge of the authored GSE pad. Parked equipment
                            // remains visible and no collision or operational
                            // participant is introduced.
                            const double CanopyGroundZ = -GseDepotCanopyMesh->GetBoundingBox().Min.Z + 3.0;
                            AddStaticAsset(TEXT("DemoRampLabGseDepotCanopy"), GseDepotCanopyMesh,
                                ToLocal({Center.X + 12.0, DepotMaxY - 10.0}, CanopyGroundZ),
                                FVector::OneVector);
                        }
                        if (Cc0PolyHavenFencePanelMesh != nullptr && Area.footprint.size() >= 4) {
                            auto* Fence = NewObject<UInstancedStaticMeshComponent>(
                                this, TEXT("DemoGseDepotPerimeterFence"));
                            Fence->SetupAttachment(SceneRoot);
                            Fence->SetStaticMesh(Cc0PolyHavenFencePanelMesh);
                            Fence->SetForcedLodModel(3);
                            Fence->SetMobility(EComponentMobility::Static);
                            Fence->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                            Fence->SetCastShadow(false);
                            Fence->RegisterComponent();
                            StaticGeometry.Add(Fence);

                            double MinX = Area.footprint.front().x_m, MaxX = MinX;
                            double MinY = Area.footprint.front().y_m, MaxY = MinY;
                            for (const auto& Point : Area.footprint) {
                                MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m);
                                MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m);
                            }
                            const double PanelSpanMeters = Cc0PolyHavenFencePanelMesh->GetBounds().BoxExtent.X * 0.02;
                            const double FenceBaseZ = FRampLabAirportPlacement::Load().OperationalLayerHeightCm + 22.0;
                            int32 FencePanelCount = 0;
                            auto AddFenceRun = [this, Fence, PanelSpanMeters, FenceBaseZ, &FencePanelCount,
                                &ToLocal](airside::Point2d Start, airside::Point2d End) {
                                const double DeltaX = End.x_m - Start.x_m;
                                const double DeltaY = End.y_m - Start.y_m;
                                const double LengthMeters = FMath::Sqrt(DeltaX * DeltaX + DeltaY * DeltaY);
                                if (LengthMeters <= 0.01 || PanelSpanMeters <= 0.01) return;
                                const int32 PanelCount = FMath::Max(1,
                                    FMath::RoundToInt(LengthMeters / PanelSpanMeters));
                                const double InstanceSpanScale = LengthMeters / (PanelCount * PanelSpanMeters);
                                const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(-DeltaY, DeltaX));
                                for (int32 PanelIndex = 0; PanelIndex < PanelCount; ++PanelIndex) {
                                    const double T = (PanelIndex + 0.5) / PanelCount;
                                    const airside::Point2d Midpoint{
                                        Start.x_m + DeltaX * T, Start.y_m + DeltaY * T};
                                    Fence->AddInstance(FTransform(FRotator(0.0f, Yaw, 0.0f),
                                        ToLocal(Midpoint, FenceBaseZ), FVector(InstanceSpanScale, 1.0, 1.0)));
                                    ++FencePanelCount;
                                }
                            };

                            // Preserve the existing service-road entrance through both
                            // side fences; the opening aligns with its 7 m authored width.
                            constexpr double RoadEntranceHalfWidthMeters = 4.0;
                            const double EntranceMinY = Center.Y - RoadEntranceHalfWidthMeters;
                            const double EntranceMaxY = Center.Y + RoadEntranceHalfWidthMeters;
                            AddFenceRun({MinX, MinY}, {MaxX, MinY});
                            AddFenceRun({MinX, MaxY}, {MaxX, MaxY});
                            AddFenceRun({MinX, MinY}, {MinX, EntranceMinY});
                            AddFenceRun({MinX, EntranceMaxY}, {MinX, MaxY});
                            AddFenceRun({MaxX, MinY}, {MaxX, EntranceMinY});
                            AddFenceRun({MaxX, EntranceMaxY}, {MaxX, MaxY});
                            UE_LOG(LogRampLab, Display,
                                TEXT("Synthetic GSE depot CC0 fence: static_panels=%d service_road_openings=2 panel_width_m=%.2f forced_lod=2 collision=false"),
                                FencePanelCount, PanelSpanMeters);
                        }
                        UE_LOG(LogRampLab, Display,
                            TEXT("Synthetic GSE staging dressing: project_baggage_train_count=%d gpu_count=2 gpl2_goldhofert_tug=%s gpl2_catering_truck=%s gpl2_baggage_cart_train=%s area=%s open_air_depot=true static=true collision=false"),
                            TrailerTrainIndex,
                            Gpl2GoldhofertPushbackMesh != nullptr ? TEXT("present") : TEXT("missing"),
                            Gpl2CateringTruckMesh != nullptr ? TEXT("present") : TEXT("missing"),
                            Gpl2BaggageCartTrainMesh != nullptr ? TEXT("present") : TEXT("missing"),
                            *Id);
                        // The depot is an open-air equipment staging area. Do not
                        // add the generic support-building proxy and roof over its
                        // footprint; that blank wall obscures the parked equipment.
                        continue;
                    }
                    if (Area.kind == "fuel_staging") {
                        if (Cc0BulkFuelStoreMesh != nullptr) {
                            const double FuelFarmCenterY = Center.Y + 12.0;
                            for (int32 Store = 0; Store < 3; ++Store)
                                AddStaticAsset(TEXT("DemoCC0BulkFuelStore"), Cc0BulkFuelStoreMesh,
                                    FVector((Center.X + (Store - 1) * 15.0) * 100.0,
                                        -FuelFarmCenterY * 100.0, 120.0), FVector::OneVector);
                            if (RampLabFuelServiceTruckMesh != nullptr) {
                                AddStaticAsset(TEXT("DemoRampLabParkedFuelServiceTruck"),
                                    RampLabFuelServiceTruckMesh,
                                    FVector((Center.X + 25.0) * 100.0,
                                        -(FuelFarmCenterY - 18.0) * 100.0, 157.0),
                                    FVector::OneVector, 180.0f);
                            }
                            const FVector2D BermCenter(Center.X, FuelFarmCenterY);
                            AddBox(TEXT("DemoFuelFarmBermWest"),
                                FVector((BermCenter.X - 25.0) * 100.0, -BermCenter.Y * 100.0, 51.0),
                                FVector(0.6, 22.0, 0.7), 0.0f, Apron, false);
                            AddBox(TEXT("DemoFuelFarmBermEast"),
                                FVector((BermCenter.X + 25.0) * 100.0, -BermCenter.Y * 100.0, 51.0),
                                FVector(0.6, 22.0, 0.7), 0.0f, Apron, false);
                            AddBox(TEXT("DemoFuelFarmBermNorth"),
                                FVector(BermCenter.X * 100.0, -(BermCenter.Y + 11.0) * 100.0, 51.0),
                                FVector(50.0, 0.6, 0.7), 0.0f, Apron, false);
                            continue;
                        }
                        // The simulator-authored FUEL_STAGING footprint anchors
                        // visual-only storage tanks; these are not simulator entities.
                        auto* FuelTankShells = NewObject<UInstancedStaticMeshComponent>(
                            this, TEXT("DemoFuelStorageTankShells"));
                        FuelTankShells->SetupAttachment(SceneRoot);
                        FuelTankShells->SetStaticMesh(CylinderMesh);
                        FuelTankShells->SetMobility(EComponentMobility::Static);
                        FuelTankShells->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        FuelTankShells->SetMaterial(0, CreateMaterial(FLinearColor(0.48f, 0.56f, 0.57f)));
                        FuelTankShells->RegisterComponent();
                        StaticGeometry.Add(FuelTankShells);

                        auto* FuelTankRoofs = NewObject<UInstancedStaticMeshComponent>(
                            this, TEXT("DemoFuelStorageTankRoofs"));
                        FuelTankRoofs->SetupAttachment(SceneRoot);
                        FuelTankRoofs->SetStaticMesh(CylinderMesh);
                        FuelTankRoofs->SetMobility(EComponentMobility::Static);
                        FuelTankRoofs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        FuelTankRoofs->SetMaterial(0, CreateMaterial(FLinearColor(0.15f, 0.19f, 0.20f)));
                        FuelTankRoofs->RegisterComponent();
                        StaticGeometry.Add(FuelTankRoofs);

                        auto* FuelTankVents = NewObject<UInstancedStaticMeshComponent>(
                            this, TEXT("DemoFuelStorageTankVents"));
                        FuelTankVents->SetupAttachment(SceneRoot);
                        FuelTankVents->SetStaticMesh(CylinderMesh);
                        FuelTankVents->SetMobility(EComponentMobility::Static);
                        FuelTankVents->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        FuelTankVents->SetMaterial(0, CreateMaterial(FLinearColor(0.10f, 0.13f, 0.14f)));
                        FuelTankVents->RegisterComponent();
                        StaticGeometry.Add(FuelTankVents);

                        const double OperationalOffsetCm = FRampLabAirportPlacement::Load().OperationalLayerHeightCm;
                        const double FuelFarmCenterY = Center.Y + 12.0;
                        constexpr double TankHeightMeters = 6.0;
                        for (int32 Tank = 0; Tank < 3; ++Tank) {
                            const double TankX = Center.X + (Tank - 1) * 21.0;
                            const FVector TankLocation(TankX * 100.0, -FuelFarmCenterY * 100.0,
                                OperationalOffsetCm + 16.0 + TankHeightMeters * 50.0);
                            FuelTankShells->AddInstance(FTransform(FRotator::ZeroRotator, TankLocation,
                                FVector(8.4, 8.4, TankHeightMeters)));
                            FuelTankRoofs->AddInstance(FTransform(FRotator::ZeroRotator,
                                TankLocation + FVector(0.0, 0.0, TankHeightMeters * 50.0 - 5.0),
                                FVector(8.15, 8.15, 0.16)));
                            FuelTankVents->AddInstance(FTransform(FRotator::ZeroRotator,
                                TankLocation + FVector(0.0, 0.0, TankHeightMeters * 50.0 + 32.0),
                                FVector(0.24, 0.24, 0.64)));
                            ++FuelStorageTankCount;
                        }

                        // Low containment walls frame the tanks while leaving the
                        // service-road side open; they have no collision or routing role.
                        const FVector2D BermCenter = FVector2D(Center.X, FuelFarmCenterY);
                        AddBox(TEXT("DemoFuelFarmBermWest"),
                            FVector((BermCenter.X - 30.0) * 100.0, -BermCenter.Y * 100.0, 51.0),
                            FVector(0.6, 26.0, 0.7), 0.0f, Apron, false);
                        AddBox(TEXT("DemoFuelFarmBermEast"),
                            FVector((BermCenter.X + 30.0) * 100.0, -BermCenter.Y * 100.0, 51.0),
                            FVector(0.6, 26.0, 0.7), 0.0f, Apron, false);
                        AddBox(TEXT("DemoFuelFarmBermNorth"),
                            FVector(BermCenter.X * 100.0, -(BermCenter.Y + 13.0) * 100.0, 51.0),
                            FVector(60.0, 0.6, 0.7), 0.0f, Apron, false);

                        for (int32 Bay = 0; Bay < 4; ++Bay) {
                            const FVector BayLocation(Center.X * 100.0 + (Bay - 1.5) * 1250.0, -Center.Y * 100.0, 48.0);
                            AddBox(TEXT("DemoFuelStagingBay"), BayLocation, FVector(9.0, 0.25, 0.12), 0.0f, Marking);
                        }
                        continue;
                    }
                    // LocationCm and SizeMeters intentionally use different units;
                    // convert all proportional position offsets before adding them.
                    const FVector Size(Bounds.X * (Area.kind == "terminal_apron" ? 0.72 : 0.64),
                        Bounds.Y * 0.30, Area.kind == "terminal_apron" ? 10.0 : 8.0);
                    const bool bUsesTerminalAsset = Area.kind == "terminal_apron"
                        && (TerminalConcourseMesh != nullptr || Cc0AirportTerminalNoBridgesMesh != nullptr
                            || OriginalFboTerminalMesh != nullptr || Cc0AirportTerminalMesh != nullptr);
                    const bool bUsesHangarAsset = Area.kind == "maintenance_overflow"
                        && (OriginalMaintenanceHangarMesh != nullptr || Cc0AircraftHangarMesh != nullptr);
                    UMaterialInstanceDynamic* StructureSurface =
                        Area.kind == "maintenance_overflow" || Area.kind == "gse_depot"
                            ? HangarFacade : Building;
                    // A real imported structure replaces the old box proxy. Keeping
                    // both put the detailed mesh on top of a second building-sized
                    // slab, obscuring its lower facade and lifting it off the pad.
                    if (!bUsesTerminalAsset && !bUsesHangarAsset)
                        AddBox(FString(TEXT("DemoBuilding_")) + Id, Location, Size, 0.0f,
                            StructureSurface);
                    if (Area.kind == "terminal_apron" && TerminalConcourseMesh != nullptr) {
                        // This original concourse is authored at metre scale.
                        // Ground its foundation on the existing support pad;
                        // it is static visual dressing with no routing role.
                        AddStaticAsset(TEXT("DemoRampLabTerminalConcourse"), TerminalConcourseMesh,
                            FVector(Location.X, Location.Y, -TerminalConcourseMesh->GetBoundingBox().Min.Z),
                            FVector::OneVector, 180.0f);
                        const FVector TowerBase = Location + FVector(
                            Size.X * 0.72 * 100.0, Size.Y * 1.55 * 100.0, -500.0);
                        if (ControlTowerMesh != nullptr)
                            AddStaticAsset(TEXT("DemoRampLabControlTower"), ControlTowerMesh,
                                TowerBase, FVector::OneVector);
                        UE_LOG(LogRampLab, Display, TEXT("GOAL53_TERMINAL_CONCOURSE asset=%s scale=1 footprint_m=210x46 collision=false"),
                            *TerminalConcourseMesh->GetPathName());
                        continue;
                    }
                    if (Area.kind == "terminal_apron" && bUsesTerminalAsset) {
                        // Prefer the original project-authored FBO terminal. Its
                        // pivot is on the foundation, and its apron facade points
                        // +Y. Derive a uniform fit from the simulator's support pad.
                        // The CC0 hall without passenger bridges fits the synthetic
                        // terminal support area while avoiding bridges that would
                        // imply gate stands absent from this scenario. Its source
                        // dimensions are 128 x 79.94 m and its materials are the
                        // already-imported CC0 PBR set. Scale it to 90% so the
                        // whole hall fits inside the 240 x 90 m synthetic support
                        // area rather than the narrower proxy-building estimate.
                        const bool bUsesDetailedCc0Hall = OriginalFboTerminalMesh == nullptr
                            && Cc0AirportTerminalNoBridgesMesh != nullptr;
                        UStaticMesh* TerminalMesh = OriginalFboTerminalMesh != nullptr
                            ? OriginalFboTerminalMesh
                            : Cc0AirportTerminalNoBridgesMesh != nullptr
                                ? Cc0AirportTerminalNoBridgesMesh : Cc0AirportTerminalMesh;
                        const double TerminalScale = bUsesDetailedCc0Hall
                            ? FMath::Min((Bounds.X * 0.72) / 128.0, 0.90)
                            : OriginalFboTerminalMesh != nullptr
                                ? FMath::Min((Bounds.X * 0.86) / 82.0, (Bounds.Y * 0.78) / 27.0)
                                : 0.68;
                        AddStaticAsset(bUsesDetailedCc0Hall ? TEXT("DemoCC0AirportTerminalNoBridges")
                                : OriginalFboTerminalMesh != nullptr
                                    ? TEXT("DemoRampLabFboTerminal") : TEXT("DemoCC0AirportTerminal"),
                            TerminalMesh, Location - FVector(0.0, 0.0, 500.0),
                            FVector(TerminalScale));
                        // Keep the existing non-colliding CC-BY tower visible
                        // after replacing the previous branch's early continue.
                        const FVector TowerBase = Location + FVector(
                            Size.X * 0.72 * 100.0, Size.Y * 1.55 * 100.0, -500.0);
                        if (ControlTowerMesh != nullptr)
                            AddStaticAsset(TEXT("DemoRampLabControlTower"), ControlTowerMesh,
                                TowerBase, FVector::OneVector);
                        continue;
                    }
                    if (Area.kind == "maintenance_overflow") {
                        if (MroHangarMesh != nullptr) {
                            // The authored gable structure replaces the rounded
                            // visual shell on the existing support footprint.
                            // Grounding and scale affect presentation only.
                            const double GroundOffsetCm = -MroHangarMesh->GetBoundingBox().Min.Z;
                            AddStaticAsset(TEXT("DemoRampLabMroHangar"), MroHangarMesh,
                                FVector(Location.X, Location.Y, GroundOffsetCm),
                                FVector(1.0, 1.25, 1.0));
                            continue;
                        }
                        if (Cc0AircraftHangarMesh != nullptr) {
                            // The imported Innerscene CC0 hangar is 75 x 62 m and
                            // centered at Z=12.5 m. The support-area proxy center is
                            // already 5 m above the pavement, so this 7.5 m offset
                            // places the mesh bottom on the pad without changing
                            // simulator geometry or adding collision.
                            AddStaticAsset(TEXT("DemoCC0AircraftHangar"), Cc0AircraftHangarMesh,
                                Location + FVector(0.0, 0.0, 750.0), FVector::OneVector);
                            continue;
                        }
                        if (OriginalMaintenanceHangarMesh != nullptr) {
                            const double GroundOffsetCm = -OriginalMaintenanceHangarMesh->GetBoundingBox().Min.Z;
                            AddStaticAsset(TEXT("DemoOriginalMaintenanceHangar"), OriginalMaintenanceHangarMesh,
                                FVector(Location.X, Location.Y, GroundOffsetCm), FVector::OneVector);
                            continue;
                        }
                        // The simulator's maintenance support footprint anchors a
                        // static gabled hangar. Its roof is purely visual and adds
                        // no operational or collision semantics.
                        const double HalfWidthMeters = Size.Y * 0.5;
                        const double RoofRiseMeters = 2.5;
                        const double RoofSlopeDegrees = FMath::RadiansToDegrees(
                            FMath::Atan2(RoofRiseMeters, HalfWidthMeters));
                        const double RoofPanelWidthMeters = FMath::Sqrt(
                            HalfWidthMeters * HalfWidthMeters + RoofRiseMeters * RoofRiseMeters);
                        const double EaveHeightCm = Size.Z * 50.0;
                        for (const double Side : {-1.0, 1.0}) {
                            const FVector RoofLocation = Location + FVector(0.0,
                                Side * HalfWidthMeters * 25.0,
                                EaveHeightCm + RoofRiseMeters * 50.0);
                            AddRotatedBox(FString::Printf(TEXT("DemoHangarRoof_%s_%d"), *Id,
                                    Side < 0.0 ? 0 : 1),
                                RoofLocation,
                                FVector(Size.X + 5.0, RoofPanelWidthMeters, 0.8),
                                FRotator(0.0, 0.0, -Side * RoofSlopeDegrees), BuildingRoof);
                        }
                        AddBox(TEXT("DemoHangarRidge_") + Id,
                            Location + FVector(0.0, 0.0, EaveHeightCm + RoofRiseMeters * 100.0 + 18.0),
                            FVector(Size.X + 7.0, 0.9, 0.35), 0.0f, BuildingRoof);
                    } else {
                        AddBox(FString(TEXT("DemoBuildingRoof_")) + Id, Location + FVector(0, 0, Size.Z * 55.0),
                            FVector(Size.X + 5.0, Size.Y + 5.0, 1.2), 0.0f, BuildingRoof);
                    }
                    if (Area.kind == "terminal_apron") {
                        // Local simulator north maps to negative Unreal Y; the
                        // apron-facing terminal facade is therefore positive Y.
                        AddBox(TEXT("DemoTerminalGlazing"), Location + FVector(0, Size.Y * 0.51 * 100.0, 40.0),
                            FVector(Size.X * 0.82, 0.6, Size.Z * 0.30), 0.0f,
                            CreateMaterial(FLinearColor(0.23f, 0.43f, 0.48f)));
                        const auto Mullion = CreateMaterial(FLinearColor(0.075f, 0.13f, 0.15f));
                        for (int32 Window = -10; Window <= 10; ++Window)
                            AddBox(FString::Printf(TEXT("DemoTerminalMullion_%d"), Window),
                                Location + FVector(Window * Size.X * 0.04 * 100.0, Size.Y * 0.516 * 100.0, 40.0),
                                FVector(0.42, 0.82, Size.Z * 0.31), 0.0f, Mullion);
                        for (int32 Rail = -1; Rail <= 1; Rail += 2)
                            AddBox(FString::Printf(TEXT("DemoTerminalGlazingRail_%d"), Rail),
                                Location + FVector(0.0, Size.Y * 0.525 * 100.0, 40.0 + Rail * Size.Z * 0.10 * 100.0),
                                FVector(Size.X * 0.82, 0.84, 0.16), 0.0f, Mullion);
                        AddBox(TEXT("DemoTerminalCanopy"), Location + FVector(0.0, Size.Y * 0.55 * 100.0, 78.0),
                            FVector(Size.X * 0.89, 3.8, 0.42), 0.0f, CreateMaterial(FLinearColor(0.16f, 0.22f, 0.23f)));
                        const auto CanopySupport = CreateMaterial(FLinearColor(0.27f, 0.30f, 0.30f));
                        for (int32 Support = -3; Support <= 3; ++Support) {
                            const double X = Support * Size.X * 0.115 * 100.0;
                            AddBox(FString::Printf(TEXT("DemoTerminalCanopySupport_%d"), Support),
                                Location + FVector(X, Size.Y * 0.55 * 100.0, -155.0),
                                FVector(0.34, 0.34, 5.9), 0.0f, CanopySupport);
                        }
                        const auto RoofEquipment = CreateMaterial(FLinearColor(0.30f, 0.33f, 0.33f));
                        for (int32 Unit = -2; Unit <= 2; ++Unit) {
                            AddBox(FString::Printf(TEXT("DemoTerminalRooftopUnit_%d"), Unit),
                                Location + FVector(Unit * Size.X * 0.17 * 100.0, -Size.Y * 0.08 * 100.0, Size.Z * 0.66 * 100.0),
                                FVector(5.2, 3.4, 1.8), 0.0f, RoofEquipment);
                        }

                        // A compact control tower gives the fictional terminal
                        // a readable airport silhouette in the overview. Its
                        // placement is derived from the terminal support-area
                        // bounds and remains collision-free scene dressing.
                        const FVector TowerBase = Location + FVector(Size.X * 0.40 * 100.0, 0.0, Size.Z * 50.0);
                        if (ControlTowerMesh != nullptr) {
                            // The project-owned tower is a static, non-colliding silhouette.
                            AddStaticAsset(TEXT("DemoRampLabControlTower"), ControlTowerMesh,
                                TowerBase, FVector::OneVector);
                        } else {
                            const auto TowerWall = CreateMaterial(FLinearColor(0.30f, 0.35f, 0.36f));
                            const auto TowerGlass = CreateMaterial(FLinearColor(0.055f, 0.17f, 0.20f));
                            const auto TowerRoof = CreateMaterial(FLinearColor(0.10f, 0.15f, 0.16f));
                            AddBox(TEXT("DemoTerminalTowerShaft"), TowerBase + FVector(0, 0, 1100),
                                FVector(7.0, 7.0, 22.0), 0.0f, TowerWall);
                            AddBox(TEXT("DemoTerminalTowerCab"), TowerBase + FVector(0, 0, 2450),
                                FVector(13.0, 9.0, 5.0), 0.0f, TowerGlass);
                            AddBox(TEXT("DemoTerminalTowerRoof"), TowerBase + FVector(0, 0, 2730),
                                FVector(14.0, 10.0, 0.7), 0.0f, TowerRoof);
                            AddBox(TEXT("DemoTerminalTowerAntenna"), TowerBase + FVector(0, 0, 3150),
                                FVector(0.18, 0.18, 8.0), 0.0f, TowerRoof);
                        }
                    } else {
                        // Repeated narrow door ribs and a high-contrast service door
                        // give the fictional depot and maintenance sheds scale cues.
                        const auto Door = CreateMaterial(FLinearColor(0.12f, 0.18f, 0.20f));
                        const int32 DoorCount = Area.kind == "maintenance_overflow" ? 4 : 2;
                        for (int32 DoorIndex = 0; DoorIndex < DoorCount; ++DoorIndex) {
                            const double X = (DoorIndex - (DoorCount - 1) * 0.5) * Size.X * 0.22 * 100.0;
                            const FVector DoorLocation = Location + FVector(X,
                                -Size.Y * 0.51 * 100.0, -Size.Z * 0.155 * 100.0);
                            AddBox(FString::Printf(TEXT("DemoServiceDoor_%s_%d"), *Id, DoorIndex),
                                DoorLocation,
                                FVector(Size.X * 0.19, 0.36, Size.Z * 0.69), 0.0f, Door);
                            for (int32 Rib = 1; Rib < 5; ++Rib)
                                AddBox(FString::Printf(TEXT("DemoServiceDoorRib_%s_%d_%d"), *Id, DoorIndex, Rib),
                                    DoorLocation + FVector(0.0, -Size.Y * 0.006 * 100.0,
                                        Size.Z * (Rib * 0.14 - 0.35) * 100.0),
                                    FVector(Size.X * 0.18, 0.18, 0.12), 0.0f, BuildingRoof);
                        }
                        AddBox(TEXT("DemoBuildingGutter_") + Id,
                            Location + FVector(0.0, -Size.Y * 0.49 * 100.0, Size.Z * 0.56 * 100.0),
                            FVector(Size.X * 0.94, 0.35, 0.28), 0.0f, BuildingRoof);
                    }
                }

                // Three passenger lounges face the synthetic apron. Their pads
                // occupy the gaps between the existing service-spur corridors.
                // These are presentation-only buildings, with no collision,
                // simulator footprint, route, gate, or operational authority.
                if (TerminalConcourseMesh != nullptr) {
                    const double GroundOffsetCm = -TerminalConcourseMesh->GetBoundingBox().Min.Z;
                    const double LoungeY[] = {378.0, 374.0, 380.0};
                    for (int32 Bay = 0; Bay < 3; ++Bay) {
                        const double X = -100.0 + Bay * 200.0;
                        // Flare the terminal pavement into the main apron. This
                        // is static scenery outside the simulator's movement
                        // surface, with no route, collision or task authority.
                        const std::vector<airside::Point2d> Pad{
                            {X - 70.0, 320.0}, {X + 70.0, 320.0},
                            {X + 45.0, 350.0}, {X + 45.0, 403.0},
                            {X - 45.0, 403.0}, {X - 45.0, 350.0}};
                        const std::vector<airside::Point2d> Access{
                            {X + 36.0, 403.0}, {X + 42.0, 403.0},
                            {X + 42.0, 426.5}, {X + 36.0, 426.5}};
                        AddFootprint(FString::Printf(TEXT("DemoVisualOnlyLoungePad_%d"), Bay), Pad, Apron, 8.0);
                        AddFootprint(FString::Printf(TEXT("DemoVisualOnlyLoungeAccess_%d"), Bay),
                            Access, ServiceRoadSurface, 8.0);
                        // The middle civic terminal has a swept roof and glazed
                        // passenger hall. Fall back to the FBO if unavailable.
                        if (Bay == 1 && CivicTerminalMesh != nullptr) {
                            const double CivicGround = -CivicTerminalMesh->GetBoundingBox().Min.Z;
                            AddStaticAsset(TEXT("DemoVisualOnlyCivicTerminal"), CivicTerminalMesh,
                                ToLocal({X, LoungeY[Bay]}, CivicGround + 8.0), FVector::OneVector, 180.0f);
                        } else if (Bay == 1 && OriginalFboTerminalMesh != nullptr) {
                            const double FboGround = -OriginalFboTerminalMesh->GetBoundingBox().Min.Z;
                            AddStaticAsset(TEXT("DemoVisualOnlyRegionalFbo"), OriginalFboTerminalMesh,
                                ToLocal({X, LoungeY[Bay]}, FboGround + 8.0), FVector(0.90));
                        } else if (RegionalConcourseMesh != nullptr) {
                            const double RegionalGround = -RegionalConcourseMesh->GetBoundingBox().Min.Z;
                            AddStaticAsset(FString::Printf(TEXT("DemoVisualOnlyRegionalConcourse_%d"), Bay),
                                RegionalConcourseMesh, ToLocal({X, LoungeY[Bay]}, RegionalGround + 8.0),
                                FVector::OneVector, 180.0f);
                        } else {
                            const double WidthScale[] = {0.36, 0.42, 0.38};
                            AddStaticAsset(FString::Printf(TEXT("DemoVisualOnlyPassengerLounge_%d"), Bay),
                                TerminalConcourseMesh, ToLocal({X, LoungeY[Bay]}, GroundOffsetCm + 8.0),
                                FVector(WidthScale[Bay], 0.78, 1.0), 180.0f);
                        }
                        // A small equipment holding bay gives each visual-only
                        // lounge a serviced airside frontage. Keep it west of
                        // the boarding pier and clear of the movement apron.
                        // These parked props have no simulator identity.
                        const double BayX = X - 48.0;
                        const double BayStartY = 327.0, BayEndY = 346.0;
                        for (const double Side : {-4.5, 4.5}) {
                            AddLocalSegment(TEXT("DemoLoungeEquipmentBayEdge"),
                                {BayX + Side, BayStartY}, {BayX + Side, BayEndY},
                                0.16, Marking, 28.0);
                        }
                        AddLocalSegment(TEXT("DemoLoungeEquipmentBayStop"),
                            {BayX - 4.5, BayEndY}, {BayX + 4.5, BayEndY}, 0.18, TaxiMarking, 28.0);
                        UStaticMesh* LoungeTractor = StandParkedTractorVariants[Bay % UE_ARRAY_COUNT(StandParkedTractorVariants)];
                        UStaticMesh* LoungeTrailer = StandParkedTrailerVariants[Bay % UE_ARRAY_COUNT(StandParkedTrailerVariants)];
                        if (LoungeTractor != nullptr) {
                            AddStaticAsset(FString::Printf(TEXT("DemoLoungeParkedTractor_%d"), Bay), LoungeTractor,
                                ToLocal({BayX, BayStartY + 2.0}, GroundedAssetZ(LoungeTractor) + 8.0),
                                FVector::OneVector, -90.0f);
                        }
                        if (LoungeTrailer != nullptr) {
                            for (int32 Cart = 0; Cart < 2; ++Cart)
                                AddStaticAsset(FString::Printf(TEXT("DemoLoungeParkedCart_%d_%d"), Bay, Cart), LoungeTrailer,
                                    ToLocal({BayX, BayStartY + 5.8 + Cart * 4.0}, GroundedAssetZ(LoungeTrailer) + 8.0),
                                    FVector::OneVector, -90.0f);
                        }
                        if (Cc0GroundPowerUnitMesh != nullptr) {
                            AddStaticAsset(FString::Printf(TEXT("DemoLoungeParkedGpu_%d"), Bay), Cc0GroundPowerUnitMesh,
                                ToLocal({BayX + 7.0, BayEndY - 3.0}, GroundedAssetZ(Cc0GroundPowerUnitMesh) + 8.0),
                                FVector::OneVector);
                        }
                        // Parked display airframes occupy only the visual-only
                        // terminal pads. They do not participate in operations.
                        UStaticMesh* ParkedTerminalAircraft = Bay == 1 ? StaticDisplayRegionalJetMesh
                            : Bay == 0 ? StaticDisplayTurbopropMesh : StaticDisplayBusinessJetMesh;
                        if (ParkedTerminalAircraft != nullptr) {
                            AddStaticAsset(FString::Printf(TEXT("DemoVisualOnlyTerminalParkedAircraft_%d"), Bay),
                                ParkedTerminalAircraft, ToLocal({X + 22.0, 340.0},
                                    -ParkedTerminalAircraft->GetBoundingBox().Min.Z + 8.0),
                                FVector::OneVector, 180.0f);
                        }
                    }
                    // Join the flared lounge pads across their unused frontage.
                    // The polygons meet the existing pads at their edges without
                    // overlapping them. Graph-derived road surfaces render above
                    // this visual-only paving at their existing heights.
                    for (int32 Gap = 0; Gap < 2; ++Gap) {
                        const double LeftLounge = -100.0 + Gap * 200.0;
                        const double RightLounge = LeftLounge + 200.0;
                        const std::vector<airside::Point2d> Frontage{
                            {LeftLounge + 70.0, 320.0}, {RightLounge - 70.0, 320.0},
                            {RightLounge - 45.0, 350.0}, {RightLounge - 45.0, 365.0},
                            {LeftLounge + 45.0, 365.0}, {LeftLounge + 45.0, 350.0}};
                        AddFootprint(FString::Printf(TEXT("DemoVisualLoungeFrontage_%d"), Gap),
                            Frontage, Apron, 8.0);
                    }
                    // Parked passenger bridges give the synthetic frontage a recognizable
                    // airside elevation. They occupy the unused lounge pads only and
                    // have no gate, collision, routing or simulator identity.
                    auto* BridgeFrame = CreateMaterial(FLinearColor(0.24f, 0.29f, 0.30f));
                    auto* BridgeRoof = CreateMaterial(FLinearColor(0.48f, 0.51f, 0.49f));
                    auto* BridgeGlass = CreateMaterial(FLinearColor(0.065f, 0.15f, 0.18f));
                    auto* BridgeRubber = CreateMaterial(FLinearColor(0.045f, 0.052f, 0.052f));
                    const auto CylinderBatch = [this](const FName Name, UMaterialInstanceDynamic* Material) {
                        auto* Batch = NewObject<UInstancedStaticMeshComponent>(this, Name);
                        Batch->SetupAttachment(SceneRoot);
                        Batch->SetStaticMesh(CylinderMesh);
                        Batch->SetMobility(EComponentMobility::Static);
                        Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Batch->SetMaterial(0, Material);
                        Batch->RegisterComponent();
                        StaticGeometry.Add(Batch);
                        return Batch;
                    };
                    auto* BridgeCylinders = CylinderBatch(TEXT("DemoBridgeRotundaBatch"), BridgeFrame);
                    auto* BridgeWheels = CylinderBatch(TEXT("DemoBridgeWheelBatch"), BridgeRubber);
                    const auto AddBridgeCylinder = [BridgeCylinders, BridgeWheels, OperationalLayerOffsetCm](
                        FVector Position, FVector Scale, FRotator Rotation, bool bWheel) {
                        Position.Z += OperationalLayerOffsetCm;
                        (bWheel ? BridgeWheels : BridgeCylinders)->AddInstance(FTransform(Rotation, Position, Scale));
                    };
                    // The glazed elevated link joins the lounges to the terminal.
                    // Its span over the service road has no supports in the road.
                    // All parts are batched, collisionless synthetic scenery.
                    auto* LinkSteel = CreateMaterial(FLinearColor(0.19f, 0.23f, 0.23f));
                    auto* LinkRoof = CreateMaterial(FLinearColor(0.42f, 0.46f, 0.44f));
                    auto* LinkGlass = CreateMaterial(FLinearColor(0.045f, 0.12f, 0.15f));
                    auto* LinkGlassLight = CreateMaterial(FLinearColor(0.075f, 0.16f, 0.18f));
                    const auto AddLink = [this, &ToLocal, LinkSteel, LinkRoof, LinkGlass, LinkGlassLight](
                        double X, double Y, double Length, bool bAlongX) {
                        const auto Part = [this, &ToLocal, X, Y, bAlongX](const TCHAR* Name,
                            double Along, double Side, double Z, double L, double W, double H,
                            UMaterialInstanceDynamic* Material) {
                            const double PX = X + (bAlongX ? Along : Side);
                            const double PY = Y + (bAlongX ? Side : Along);
                            AddBox(Name, ToLocal({PX, PY}, Z * 100.0),
                                bAlongX ? FVector(L, W, H) : FVector(W, L, H), 0.0f, Material);
                        };
                        Part(TEXT("DemoLinkFloor"), 0, 0, 6.25, Length, 4.5, 0.45, LinkSteel);
                        Part(TEXT("DemoLinkRoof"), 0, 0, 10.15, Length + 0.2, 4.9, 0.25, LinkRoof);
                        const int32 Bays = FMath::CeilToInt(Length / 4.0);
                        const double BayLength = Length / Bays;
                        for (int32 I = 0; I < Bays; ++I) {
                            const double Along = -Length / 2 + (I + 0.5) * BayLength;
                            for (const double Side : {-2.08, 2.08}) {
                                Part(TEXT("DemoLinkGlazing"), Along, Side, 8.2, BayLength - 0.16, 0.12, 3.4,
                                    I % 7 == 1 ? LinkGlassLight : LinkGlass);
                                Part(TEXT("DemoLinkMullion"), Along - BayLength / 2, Side, 8.2,
                                    0.15, 0.22, 3.7, LinkSteel);
                            }
                        }
                        for (const double Side : {-2.08, 2.08})
                            Part(TEXT("DemoLinkSill"), 0, Side, 6.55, Length, 0.24, 0.25, LinkSteel);
                        const int32 Supports = FMath::Max(1, FMath::CeilToInt(Length / 16.0));
                        for (int32 I = 0; I < Supports; ++I) {
                            const double Along = -Length / 2 + (I + 0.5) * Length / Supports;
                            const double PY = Y + (bAlongX ? 0.0 : Along);
                            if (PY > 423.0 && PY < 437.0) continue;
                            Part(TEXT("DemoLinkPier"), Along, 0, 3.05, 0.55, 0.75, 6.1, LinkSteel);
                        }
                    };
                    // Separate glazed airside piers extend each lounge toward
                    // its visual-only apron pad. Keep the gaps between lounges
                    // open and the complete structure outside movement surfaces.
                    auto* PierDrums = CylinderBatch(TEXT("DemoAirsidePierDrums"), LinkGlass);
                    auto* PierCaps = CylinderBatch(TEXT("DemoAirsidePierCaps"), LinkRoof);
                    for (const double LoungeX : {-100.0, 100.0, 300.0}) {
                        const double PierX = LoungeX - 24.0;
                        AddLink(PierX, 353.5, 21.0, false);
                        FVector DrumPosition = ToLocal({PierX, 343.0}, 820.0);
                        DrumPosition.Z += OperationalLayerOffsetCm;
                        PierDrums->AddInstance(FTransform(FRotator::ZeroRotator, DrumPosition,
                            FVector(5.4, 5.4, 3.7)));
                        FVector CapPosition = ToLocal({PierX, 343.0}, 1020.0);
                        CapPosition.Z += OperationalLayerOffsetCm;
                        PierCaps->AddInstance(FTransform(FRotator::ZeroRotator, CapPosition,
                            FVector(5.8, 5.8, 0.28)));
                        for (int32 Rib = 0; Rib < 12; ++Rib) {
                            const double Angle = Rib * UE_TWO_PI / 12.0;
                            AddBox(TEXT("DemoAirsidePierMullion"),
                                ToLocal({PierX + 2.7 * FMath::Cos(Angle),
                                    343.0 + 2.7 * FMath::Sin(Angle)}, 820.0),
                                FVector(0.16, 0.16, 3.8), 0.0f, LinkSteel);
                        }
                    }
                    // Connect the visual-only parked aircraft to the lounge piers.
                    // The sloping boarding tunnels are scenery and never create
                    // simulator gates, tasks or collision geometry.
                    for (int32 Bay = 0; Bay < 3; ++Bay) {
                        UStaticMesh* Aircraft = Bay == 1 ? StaticDisplayRegionalJetMesh.Get()
                            : Bay == 0 ? StaticDisplayTurbopropMesh.Get() : StaticDisplayBusinessJetMesh.Get();
                        if (Aircraft == nullptr) continue;
                        const double LoungeX = -100.0 + Bay * 200.0;
                        const double PierX = LoungeX - 24.0;
                        const FBox Bounds = Aircraft->GetBoundingBox();
                        const double AircraftLength = Bounds.GetSize().X / 100.0;
                        const double AircraftHeight = Bounds.GetSize().Z / 100.0;
                        const double AircraftX = LoungeX + 22.0;
                        // The display mesh faces along X with its nose
                        // toward the boarding tunnel at yaw 180.
                        const double DoorX = AircraftX - AircraftLength * 0.32;
                        const double DoorY = 343.0;
                        const double StartX = PierX + 2.0;
                        const double StartY = 343.0;
                        const double Run = DoorX - StartX;
                        if (Run < 5.0) continue;
                        const double EndFloor = FMath::Clamp(AircraftHeight * 0.42, 2.8, 4.0);
                        const double StartFloor = 6.25;
                        const double Rise = EndFloor - StartFloor;
                        const float Pitch = FMath::RadiansToDegrees(FMath::Atan2(Rise, Run));
                        const double Span = FMath::Sqrt(Run * Run + Rise * Rise);
                        const auto TunnelPart = [&](const TCHAR* Name, double T, double Side,
                            double Height, double Length, double Width, double Thickness,
                            UMaterialInstanceDynamic* Material) {
                            AddRotatedBox(Name, ToLocal({StartX + T * Run, StartY + Side},
                                (StartFloor + T * Rise + Height) * 100.0),
                                FVector(Length, Width, Thickness), FRotator(Pitch, 0.0, 0.0), Material);
                        };
                        TunnelPart(TEXT("DemoBoardingTunnelFloor"), 0.5, 0, 0, Span, 2.6, 0.30, BridgeFrame);
                        TunnelPart(TEXT("DemoBoardingTunnelRoof"), 0.5, 0, 2.8, Span, 2.9, 0.22, BridgeRoof);
                        const int32 Panels = FMath::CeilToInt(Span / 3.0);
                        for (int32 Panel = 0; Panel < Panels; ++Panel) {
                            const double T = (Panel + 0.5) / Panels;
                            for (const double Side : {-1.25, 1.25}) {
                                TunnelPart(TEXT("DemoBoardingTunnelGlass"), T, Side, 1.4,
                                    Span / Panels - 0.10, 0.12, 2.5, BridgeGlass);
                                TunnelPart(TEXT("DemoBoardingTunnelFrame"), static_cast<double>(Panel) / Panels,
                                    Side, 1.4, 0.13, 0.17, 2.8, BridgeFrame);
                            }
                        }
                        AddBox(TEXT("DemoBoardingCabFloor"), ToLocal({DoorX, DoorY}, EndFloor * 100.0),
                            FVector(2.3, 3.0, 0.32), 0.0f, BridgeFrame);
                        AddBox(TEXT("DemoBoardingCabRoof"), ToLocal({DoorX, DoorY}, (EndFloor + 2.8) * 100.0),
                            FVector(2.5, 3.2, 0.24), 0.0f, BridgeRoof);
                        for (int32 Rib = 0; Rib < 4; ++Rib) {
                            AddBox(TEXT("DemoBoardingCabBellows"),
                                ToLocal({DoorX - 0.9 + Rib * 0.30, DoorY}, (EndFloor + 1.4) * 100.0),
                                FVector(0.10, 3.0, 2.7), 0.0f, BridgeRubber);
                        }
                        const double SupportX = StartX + Run * 0.74;
                        const double SupportTop = StartFloor + Rise * 0.74 - 0.15;
                        AddBox(TEXT("DemoBoardingLiftColumn"), ToLocal({SupportX, DoorY}, SupportTop * 50.0),
                            FVector(0.42, 0.42, SupportTop), 0.0f, BridgeFrame);
                        AddBox(TEXT("DemoBoardingWheelBeam"), ToLocal({SupportX, DoorY}, 85.0),
                            FVector(0.7, 3.0, 0.30), 0.0f, BridgeFrame);
                        for (const double Side : {-1.35, 1.35}) {
                            AddBridgeCylinder(ToLocal({SupportX, DoorY + Side}, 45.0),
                                FVector(0.85, 0.85, 0.24), FRotator(0, 0, 90), true);
                        }
                    }
                    // Short links lead from each lounge to a ground-level
                    // entrance core. A continuous elevated corridor across the
                    // frontage obscured the individual terminal silhouettes.
                    for (const double X : {-100.0, 100.0, 300.0}) {
                        AddLink(X, 400.0, 20.0, false);
                        AddBox(TEXT("DemoLoungeEntranceCore"), ToLocal({X, 410.0}, 480.0),
                            FVector(5.8, 5.8, 9.6), 0.0f, LinkSteel);
                        AddBox(TEXT("DemoLoungeEntranceGlazing"), ToLocal({X, 413.0}, 480.0),
                            FVector(4.9, 0.18, 8.5), 0.0f, LinkGlass);
                        AddBox(TEXT("DemoLoungeEntranceDoor"), ToLocal({X, 413.15}, 145.0),
                            FVector(2.2, 0.20, 2.9), 0.0f, LinkGlassLight);
                        AddBox(TEXT("DemoLoungeEntranceRoof"), ToLocal({X, 410.0}, 975.0),
                            FVector(6.3, 6.3, 0.3), 0.0f, LinkRoof);
                    }
                    UE_LOG(LogRampLab, Display,
                        TEXT("Synthetic passenger frontage: three lounges and short entrance links, no collision or simulator entities"));
                }

                // A covered baggage staging court occupies the unused space
                // east of the A5 service corridor. This is scenery
                // only and has no simulator identity, route or collision.
                if (RampLabBaggageTractorVariant1Mesh != nullptr && RampLabBaggageTrailerVariant1Mesh != nullptr) {
                    // Keep the court clear of the civic terminal and its entrance.
                    constexpr double CourtCenterX = 495.0;
                    const std::vector<airside::Point2d> Court{
                        {CourtCenterX - 30.0, 342.0}, {CourtCenterX + 30.0, 342.0},
                        {CourtCenterX + 30.0, 408.0}, {CourtCenterX - 30.0, 408.0}};
                    const std::vector<airside::Point2d> CourtAccess{
                        {CourtCenterX - 4.0, 408.0}, {CourtCenterX + 4.0, 408.0},
                        {CourtCenterX + 4.0, 426.5}, {CourtCenterX - 4.0, 426.5}};
                    AddFootprint(TEXT("DemoVisualBaggageCourt"), Court, Apron, 8.0);
                    AddFootprint(TEXT("DemoVisualBaggageCourtAccess"), CourtAccess, ServiceRoadSurface, 8.0);
                    auto* CourtSteel = CreateMaterial(FLinearColor(0.15f, 0.19f, 0.20f));
                    auto* CourtRoof = CreateMaterial(FLinearColor(0.30f, 0.34f, 0.34f));
                    for (int32 Bay = 0; Bay < 4; ++Bay) {
                        const double X = CourtCenterX - 21.0 + Bay * 14.0;
                        for (const double Y : {365.0, 389.0}) {
                            AddBox(TEXT("DemoBaggageCourtColumn"), ToLocal({X, Y}, 215.0),
                                FVector(0.25, 0.25, 4.1), 0.0f, CourtSteel);
                            AddBox(TEXT("DemoBaggageCourtColumnFoot"), ToLocal({X, Y}, 28.0),
                                FVector(0.65, 0.65, 0.30), 0.0f, CourtSteel);
                        }
                    }
                    AddBox(TEXT("DemoBaggageCourtRoof"), ToLocal({CourtCenterX, 377.0}, 435.0),
                        FVector(44.0, 25.0, 0.35), 0.0f, CourtRoof);
                    for (int32 Rib = 0; Rib < 22; ++Rib) {
                        AddBox(TEXT("DemoBaggageCourtRoofRib"), ToLocal({CourtCenterX - 21.0 + Rib * 2.0, 377.0}, 455.0),
                            FVector(0.08, 24.5, 0.08), 0.0f, CourtSteel);
                    }
                    for (int32 Lane = 0; Lane < 3; ++Lane) {
                        const double X = CourtCenterX - 14.0 + Lane * 14.0;
                        for (const double Side : {-2.8, 2.8})
                            AddLocalSegment(TEXT("DemoBaggageCourtLane"), {X + Side, 361.0},
                                {X + Side, 394.0}, 0.14, Marking, 28.0);
                        UStaticMesh* Tractor = StandParkedTractorVariants[Lane];
                        UStaticMesh* Trailer = StandParkedTrailerVariants[Lane];
                        if (Tractor == nullptr || Trailer == nullptr) continue;
                        AddStaticAsset(TEXT("DemoVisualBaggageCourtTractor"), Tractor,
                            ToLocal({X, 369.0}, GroundedAssetZ(Tractor)), FVector::OneVector, -90.0f);
                        for (int32 Cart = 0; Cart < 2; ++Cart)
                            AddStaticAsset(TEXT("DemoVisualBaggageCourtTrailer"), Trailer,
                                ToLocal({X, 372.7 + Cart * 4.0}, GroundedAssetZ(Trailer)),
                                FVector::OneVector, -90.0f);
                    }
                    UE_LOG(LogRampLab, Display, TEXT("Synthetic covered baggage court: static=true collision=false simulator_entity=false"));
                }

                // Fill the landside gap between the terminal and the simulator's
                // maintenance pad with a project-authored hangar. This is static
                // synthetic-airport scenery only: it has no simulator identity,
                // route, task, collision, or operational footprint.
                if (OriginalMaintenanceHangarMesh != nullptr) {
                    const double GroundOffsetCm = -OriginalMaintenanceHangarMesh->GetBoundingBox().Min.Z;
                    AddStaticAsset(TEXT("DemoVisualOnlySecondaryHangar"), OriginalMaintenanceHangarMesh,
                        ToLocal({300.0, 492.0}, GroundOffsetCm), FVector::OneVector);
                    UE_LOG(LogRampLab, Display,
                        TEXT("Synthetic campus visual-only hangar: asset=maintenance_hangar local_x_m=300 local_y_m=492 collision=false simulator_entity=false"));
                }
                if (OriginalAirsideOpsAnnexMesh != nullptr) {
                    const double GroundOffsetCm = -OriginalAirsideOpsAnnexMesh->GetBoundingBox().Min.Z;
                    AddStaticAsset(TEXT("DemoVisualOnlyAirsideOpsAnnex"), OriginalAirsideOpsAnnexMesh,
                        ToLocal({380.0, 492.0}, GroundOffsetCm), FVector::OneVector);
                    // A second workshop sits between the A1 and A2 service
                    // corridors, giving the apron a nearby industrial frontage.
                    // Its pad and access strip are visual-only scenery and do
                    // not add routes, tasks, collision or simulator entities.
                    const std::vector<airside::Point2d> WorkshopPad{
                        {-350.0, 350.0}, {-250.0, 350.0}, {-250.0, 405.0}, {-350.0, 405.0}};
                    const std::vector<airside::Point2d> WorkshopAccess{
                        {-304.0, 405.0}, {-296.0, 405.0}, {-296.0, 426.5}, {-304.0, 426.5}};
                    AddFootprint(TEXT("DemoVisualOnlyWorkshopPad"), WorkshopPad, Apron, 8.0);
                    AddFootprint(TEXT("DemoVisualOnlyWorkshopAccess"), WorkshopAccess, ServiceRoadSurface, 8.0);
                    AddStaticAsset(TEXT("DemoVisualOnlyApronWorkshop"), OriginalAirsideOpsAnnexMesh,
                        ToLocal({-293.0, 377.0}, GroundOffsetCm + 10.0), FVector::OneVector, 180.0f);
                    UE_LOG(LogRampLab, Display,
                        TEXT("Synthetic campus visual-only ops annex: asset=SM_RampLabAirsideOpsAnnex local_x_m=380 local_y_m=492 collision=false simulator_entity=false"));
                }
                if (OriginalCargoHangarMesh != nullptr) {
                    // A dedicated visual freight apron connects the cargo hall to
                    // the landside service road. It has no collision, routes,
                    // assignments or simulator entities.
                    const std::vector<airside::Point2d> CargoApron{
                        {125.0, 477.0}, {205.0, 477.0}, {205.0, 531.0}, {125.0, 531.0}};
                    const std::vector<airside::Point2d> CargoAccess{
                        {161.0, 426.5}, {169.0, 426.5}, {169.0, 477.0}, {161.0, 477.0}};
                    AddFootprint(TEXT("DemoVisualCargoApron"), CargoApron, Apron, 8.0);
                    AddFootprint(TEXT("DemoVisualCargoAccess"), CargoAccess, ServiceRoadSurface, 8.0);
                    auto* Alloy = CreateMaterial(FLinearColor(0.48f, 0.52f, 0.51f));
                    auto* Frame = CreateMaterial(FLinearColor(0.16f, 0.19f, 0.18f));
                    auto* Door = CreateMaterial(FLinearColor(0.30f, 0.34f, 0.33f));
                    auto* Rubber = CreateMaterial(FLinearColor(0.025f, 0.027f, 0.025f));
                    auto* Wheels = NewObject<UInstancedStaticMeshComponent>(this, TEXT("DemoCargoDollyWheels"));
                    Wheels->SetupAttachment(SceneRoot);
                    Wheels->SetStaticMesh(CylinderMesh);
                    Wheels->SetMobility(EComponentMobility::Static);
                    Wheels->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Wheels->SetMaterial(0, Rubber);
                    Wheels->RegisterComponent();
                    StaticGeometry.Add(Wheels);

                    // Extruded lower shoulders follow an aircraft ULD container
                    // profile. One procedural mesh holds all container shells.
                    TArray<FVector> UldVertices, UldNormals;
                    TArray<FVector2D> UldUvs;
                    TArray<int32> UldTriangles;
                    const auto AddUldFace = [&UldVertices, &UldNormals, &UldUvs, &UldTriangles](
                        TArray<FVector> Face, const FVector& Center) {
                        FVector Normal = FVector::CrossProduct(Face[1] - Face[0], Face[2] - Face[0]).GetSafeNormal();
                        FVector FaceCenter = FVector::ZeroVector;
                        for (const FVector& Point : Face) FaceCenter += Point;
                        FaceCenter /= static_cast<double>(Face.Num());
                        if (FVector::DotProduct(Normal, FaceCenter - Center) < 0.0) {
                            Algo::Reverse(Face);
                            Normal *= -1.0;
                        }
                        const int32 First = UldVertices.Num();
                        for (int32 Index = 0; Index < Face.Num(); ++Index) {
                            UldVertices.Add(Face[Index]);
                            UldNormals.Add(Normal);
                            UldUvs.Add(FVector2D(Index == 1 || Index == 2 ? 1.0 : 0.0, Index >= 2 ? 1.0 : 0.0));
                        }
                        for (int32 Index = 1; Index + 1 < Face.Num(); ++Index) {
                            UldTriangles.Add(First);
                            UldTriangles.Add(First + Index);
                            UldTriangles.Add(First + Index + 1);
                        }
                    };
                    const FVector2D Profile[] = {
                        {-76.0, 0.0}, {76.0, 0.0}, {110.0, 48.0},
                        {110.0, 155.0}, {-110.0, 155.0}, {-110.0, 48.0}};
                    int32 UldCount = 0;
                    for (int32 Row = 0; Row < 2; ++Row) {
                        for (int32 Bay = 0; Bay < 6; ++Bay) {
                            const double X = 135.0 + Bay * 12.0;
                            const double Y = 516.0 - Row * 13.0;
                            // AddBox uses the local grade and applies the
                            // operational height offset internally.
                            const auto Part = [this, &ToLocal, X, Y](const TCHAR* Name,
                                double DX, double DY, double Z, FVector Size,
                                UMaterialInstanceDynamic* Material, float Pitch = 0.0f) {
                                AddRotatedBox(Name, ToLocal({X + DX, Y + DY}, Z + 8.0),
                                    Size, FRotator(Pitch, 0.0f, 0.0f), Material);
                            };
                            Part(TEXT("DemoCargoDollyFrame"), 0, 0, 40, FVector(2.5, 2.25, 0.16), Frame);
                            Part(TEXT("DemoCargoDollyDeck"), 0, 0, 51, FVector(2.45, 2.15, 0.08), Alloy);
                            for (double Side : {-1.0, 1.0}) {
                                for (double Axle : {-0.72, 0.72}) {
                                    Wheels->AddInstance(FTransform(FRotator(90, 0, 0),
                                        ToLocal({X + Side * 1.08, Y + Axle},
                                            OperationalLayerOffsetCm + 8.0 + 17.0),
                                        FVector(0.34, 0.34, 0.16)));
                                }
                            }
                            // Some dollies are empty after unloading, breaking
                            // up the repeated container silhouettes.
                            if (Row == 1 && (Bay == 1 || Bay == 3 || Bay == 5)) continue;
                            const FVector Base = ToLocal({X, Y}, OperationalLayerOffsetCm + 8.0 + 55.0);
                            const FVector Center = Base + FVector(0, 0, 77.5);
                            TArray<FVector> Ends[2];
                            for (int32 End = 0; End < 2; ++End) {
                                const double DY = End == 0 ? -78.0 : 78.0;
                                for (const FVector2D& P : Profile)
                                    Ends[End].Add(Base + FVector(P.X, DY, P.Y));
                                AddUldFace(Ends[End], Center);
                            }
                            for (int32 Edge = 0; Edge < UE_ARRAY_COUNT(Profile); ++Edge) {
                                const int32 Next = (Edge + 1) % UE_ARRAY_COUNT(Profile);
                                AddUldFace({Ends[0][Edge], Ends[0][Next], Ends[1][Next], Ends[1][Edge]}, Center);
                            }
                            // Recessed door, retaining rails and corner posts
                            // give each container a readable mechanical face.
                            Part(TEXT("DemoUldDoor"), 0, -0.79, 130, FVector(1.85, 0.025, 1.22), Door);
                            for (double DX : {-0.98, 0.98})
                                Part(TEXT("DemoUldDoorPost"), DX, -0.81, 130,
                                    FVector(0.055, 0.045, 1.40), Alloy);
                            for (double Z : {75.0, 109.0, 143.0, 177.0, 200.0})
                                Part(TEXT("DemoUldDoorRail"), 0, -0.82, Z,
                                    FVector(1.90, 0.04, 0.035), Alloy);
                            ++UldCount;
                        }
                    }
                    auto* Ulds = NewObject<UProceduralMeshComponent>(this, TEXT("DemoCargoUldShells"));
                    Ulds->SetupAttachment(SceneRoot);
                    Ulds->SetMobility(EComponentMobility::Static);
                    Ulds->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Ulds->CreateMeshSection(0, UldVertices, UldTriangles, UldNormals, UldUvs, {}, {}, false);
                    Ulds->SetMaterial(0, Alloy);
                    Ulds->RegisterComponent();
                    StaticGeometry.Add(Ulds);
                    for (double X : {135.0, 147.0, 159.0, 171.0, 183.0, 195.0}) {
                        for (double Side : {-1.8, 1.8})
                            AddLocalSegment(TEXT("DemoCargoBaySide"), {X + Side, 500.0},
                                {X + Side, 519.0}, 0.12, Marking, 28.0);
                        AddLocalSegment(TEXT("DemoCargoBayEnd"), {X - 1.8, 519.0},
                            {X + 1.8, 519.0}, 0.12, Marking, 28.0);
                    }
                    auto* CargoSign = NewObject<UTextRenderComponent>(this, TEXT("DemoCargoHallSign"));
                    CargoSign->SetupAttachment(SceneRoot);
                    CargoSign->SetText(FText::FromString(TEXT("CARGO OPERATIONS")));
                    CargoSign->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
                    CargoSign->SetVerticalAlignment(EVerticalTextAligment::EVRTA_TextCenter);
                    CargoSign->SetWorldSize(110.0f);
                    CargoSign->SetTextRenderColor(FColor(235, 231, 213));
                    CargoSign->SetWorldLocation(ToLocal({165.0, 529.7}, OperationalLayerOffsetCm + 1233.0));
                    CargoSign->SetWorldRotation(FRotator(0.0f, 90.0f, 0.0f));
                    CargoSign->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    CargoSign->RegisterComponent();
                    AirportMarkings.Add(CargoSign);
                    if (RampLabBaggageTractorVariant1Mesh != nullptr) {
                        UStaticMesh* Tractor = RampLabBaggageTractorVariant1Mesh;
                        AddStaticAsset(TEXT("DemoCargoParkedTowTractor"), Tractor,
                            ToLocal({152.0, 492.0}, 8.0 - Tractor->GetBoundingBox().Min.Z),
                            FVector::OneVector, 90.0f);
                    }
                    if (RampLabBaggageTractorVariant2Mesh != nullptr) {
                        UStaticMesh* Tractor = RampLabBaggageTractorVariant2Mesh;
                        AddStaticAsset(TEXT("DemoCargoParkedTowTractor"), Tractor,
                            ToLocal({184.0, 491.0}, 8.0 - Tractor->GetBoundingBox().Min.Z),
                            FVector::OneVector, -90.0f);
                    }
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_VISUAL_CARGO_APRON uld_dollies=%d collision=false simulator_entities=false"), UldCount);
                }
                if (OriginalCargoHangarMesh != nullptr) {
                    const double GroundOffsetCm = -OriginalCargoHangarMesh->GetBoundingBox().Min.Z;
                    AddStaticAsset(TEXT("DemoVisualOnlyCargoHangar"), OriginalCargoHangarMesh,
                        ToLocal({165.0, 552.0}, GroundOffsetCm), FVector::OneVector, 180.0f);
                    UE_LOG(LogRampLab, Display,
                        TEXT("Synthetic campus visual-only cargo hall: asset=SM_RampLabCargoHangar local_x_m=165 local_y_m=552 collision=false simulator_entity=false"));
                }
                // A small maintenance overflow court sits west of the active
                // apron. Its aircraft are explicitly static display scenery;
                // the simulator retains its original surface and route graph.
                if (OriginalMaintenanceHangarMesh != nullptr && StaticDisplayRegionalJetMesh != nullptr
                    && StaticDisplayBusinessJetMesh != nullptr) {
                    const std::vector<airside::Point2d> MaintenanceCourt{
                        {-532.0, 330.0}, {-448.0, 330.0}, {-440.0, 338.0},
                        {-440.0, 412.0}, {-448.0, 420.0}, {-532.0, 420.0},
                        {-540.0, 412.0}, {-540.0, 338.0}};
                    const std::vector<airside::Point2d> CourtAccess{
                        {-494.0, 320.0}, {-478.0, 320.0}, {-478.0, 331.0}, {-494.0, 331.0}};
                    AddFootprint(TEXT("DemoVisualMaintenanceCourt"), MaintenanceCourt, Apron, 8.0);
                    AddFootprint(TEXT("DemoVisualMaintenanceCourtAccess"), CourtAccess, ServiceRoadSurface, 8.0);
                    UStaticMesh* CourtHangar = MroHangarMesh != nullptr ? MroHangarMesh.Get() : OriginalMaintenanceHangarMesh.Get();
                    const double HangarZ = -CourtHangar->GetBoundingBox().Min.Z * 0.62 + 8.0;
                    AddStaticAsset(TEXT("DemoVisualMaintenanceCourtHangar"), CourtHangar,
                        ToLocal({-500.0, 401.0}, HangarZ), FVector(0.62), 180.0f);
                    UStaticMesh* StoredAircraft[] = {StaticDisplayRegionalJetMesh, StaticDisplayBusinessJetMesh};
                    const double AircraftX[] = {-515.0, -476.0};
                    for (int32 Bay = 0; Bay < 2; ++Bay) {
                        UStaticMesh* Mesh = StoredAircraft[Bay];
                        const double X = AircraftX[Bay];
                        AddStaticAsset(FString::Printf(TEXT("DemoVisualMaintenanceStoredAircraft_%d"), Bay),
                            Mesh, ToLocal({X, 360.0}, -Mesh->GetBoundingBox().Min.Z + 8.0),
                            FVector::OneVector, 0.0f);
                        for (const double Side : {-1.0, 1.0}) {
                            AddLocalSegment(TEXT("DemoMaintenanceParkingGuide"),
                                {X + Side * 15.0, 344.0}, {X + Side * 15.0, 381.0},
                                0.14, Marking, 28.0);
                        }
                        AddLocalSegment(TEXT("DemoMaintenanceParkingStop"),
                            {X - 15.0, 381.0}, {X + 15.0, 381.0}, 0.18, TaxiMarking, 28.0);
                    }
                    UE_LOG(LogRampLab, Display,
                        TEXT("GOAL53_VISUAL_MAINTENANCE_COURT aircraft=2 hangar=true collision=false simulator_entities=false design_unchanged=true"));
                }
                if (StaticDisplayTurbopropMesh != nullptr) {
                    const auto DisplayAircraftGroundOffset = [](UStaticMesh* Mesh) {
                        return Mesh != nullptr ? -Mesh->GetBoundingBox().Min.Z + 3.0 : 3.0;
                    };
                    // This rounded display pad is static and non-colliding; it
                    // adds no surface, route, support area, or authority to the
                    // simulator's AirportDesign.
                    auto* DisplayPad = NewObject<UProceduralMeshComponent>(this,
                        TEXT("DemoVisualOnlyMaintenanceDisplayPad"));
                    DisplayPad->SetupAttachment(SceneRoot);
                    DisplayPad->SetMobility(EComponentMobility::Static);
                    DisplayPad->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    DisplayPad->SetCastShadow(false);
                    TArray<FVector> PadVertices{FVector::ZeroVector};
                    TArray<FVector> PadNormals{FVector::UpVector};
                    TArray<FVector2D> PadUvs{FVector2D(0.5, 0.5)};
                    TArray<FColor> PadColors{FColor::White};
                    TArray<FProcMeshTangent> PadTangents{FProcMeshTangent(FVector::ForwardVector, false)};
                    TArray<int32> PadTriangles;
                    constexpr double PadHalfWidthCm = 4500.0;
                    constexpr double PadHalfLengthCm = 3500.0;
                    constexpr double PadCornerRadiusCm = 450.0;
                    constexpr int32 PadCornerSegments = 6;
                    struct FDisplayPadCorner { FVector2D Center; double StartDegrees; double EndDegrees; };
                    const FDisplayPadCorner PadCorners[] = {
                        {FVector2D(PadHalfWidthCm - PadCornerRadiusCm, PadHalfLengthCm - PadCornerRadiusCm), 0.0, 90.0},
                        {FVector2D(-PadHalfWidthCm + PadCornerRadiusCm, PadHalfLengthCm - PadCornerRadiusCm), 90.0, 180.0},
                        {FVector2D(-PadHalfWidthCm + PadCornerRadiusCm, -PadHalfLengthCm + PadCornerRadiusCm), 180.0, 270.0},
                        {FVector2D(PadHalfWidthCm - PadCornerRadiusCm, -PadHalfLengthCm + PadCornerRadiusCm), 270.0, 360.0},
                    };
                    for (const auto& Corner : PadCorners) {
                        for (int32 Segment = 0; Segment <= PadCornerSegments; ++Segment) {
                            const double Alpha = static_cast<double>(Segment) / PadCornerSegments;
                            const double Angle = FMath::DegreesToRadians(
                                FMath::Lerp(Corner.StartDegrees, Corner.EndDegrees, Alpha));
                            const double X = Corner.Center.X + PadCornerRadiusCm * FMath::Cos(Angle);
                            const double Y = Corner.Center.Y + PadCornerRadiusCm * FMath::Sin(Angle);
                            PadVertices.Emplace(X, Y, 0.0);
                            PadNormals.Add(FVector::UpVector);
                            PadUvs.Emplace(X / 1000.0, Y / 1000.0);
                            PadColors.Add(FColor::White);
                            PadTangents.Emplace(FVector::ForwardVector, false);
                        }
                    }
                    const int32 PadPerimeterCount = PadVertices.Num() - 1;
                    for (int32 Vertex = 0; Vertex < PadPerimeterCount; ++Vertex) {
                        PadTriangles.Add(0);
                        PadTriangles.Add(((Vertex + 1) % PadPerimeterCount) + 1);
                        PadTriangles.Add(Vertex + 1);
                    }
                    DisplayPad->CreateMeshSection(0, PadVertices, PadTriangles, PadNormals,
                        PadUvs, PadColors, PadTangents, false);
                    DisplayPad->SetMaterial(0, Apron);
                    const FRampLabAirportPlacement DisplayPadPlacement = FRampLabAirportPlacement::Load();
                    DisplayPad->SetWorldLocation(ToLocal({300.0, 590.0},
                        DisplayPadPlacement.OperationalLayerHeightCm + 0.5));
                    DisplayPad->RegisterComponent();
                    StaticGeometry.Add(DisplayPad);
                    AddStaticAsset(TEXT("DemoVisualOnlyMaintenanceRegionalJet"), StaticDisplayRegionalJetMesh,
                        ToLocal({274.0, 590.0}, DisplayAircraftGroundOffset(StaticDisplayRegionalJetMesh)),
                        FVector::OneVector, -90.0f);
                    AddStaticAsset(TEXT("DemoVisualOnlyMaintenanceBusinessJet"), StaticDisplayBusinessJetMesh,
                        ToLocal({303.5, 590.0}, DisplayAircraftGroundOffset(StaticDisplayBusinessJetMesh)),
                        FVector::OneVector, -90.0f);
                    AddStaticAsset(TEXT("DemoVisualOnlyMaintenanceTurboprop"), StaticDisplayTurbopropMesh,
                        ToLocal({330.0, 590.0}, DisplayAircraftGroundOffset(StaticDisplayTurbopropMesh)),
                        FVector::OneVector, -90.0f);
                    UE_LOG(LogRampLab, Display,
                        TEXT("Synthetic campus visual-only maintenance display: pad=90x70m center_local_x_m=300 center_local_y_m=590 aircraft=SM_CC0RegionalJetAirliner,SM_CC0MidsizeBusinessJet,SM_CC0RegionalTurbopropAirliner yaw_deg=0 collision=false simulator_entities=false airport_design_surface=false"));
                }

                // Static airport dressing is deliberately clear of every
                // simulator-authored movement surface and has no collision.
                const auto FenceMaterial = CreateMaterial(FLinearColor(0.19f, 0.23f, 0.22f));
                const auto FenceShadow = CreateMaterial(FLinearColor(0.10f, 0.14f, 0.14f));
                auto* FencePosts = NewObject<UInstancedStaticMeshComponent>(this, TEXT("DemoPerimeterFencePosts"));
                FencePosts->SetupAttachment(SceneRoot);
                FencePosts->SetStaticMesh(CubeMesh);
                FencePosts->SetMobility(EComponentMobility::Static);
                FencePosts->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                FencePosts->SetMaterial(0, FenceMaterial);
                FencePosts->RegisterComponent();
                for (const double X : {-760.0, 760.0}) {
                    for (double Y = -42.0; Y < 590.0; Y += 8.0) {
                        const FVector PostLocation = ToLocal({X, Y}, 0.0) + FVector(0, 0, 110);
                        FencePosts->AddInstance(FTransform(FRotator::ZeroRotator, PostLocation, FVector(0.12, 0.12, 2.2)));
                    }
                    AddBox(FString::Printf(TEXT("DemoPerimeterRailLow_%d"), static_cast<int32>(X)),
                        ToLocal({X, 274.0}, 0.0) + FVector(0, 0, 60), FVector(0.08, 6.3, 0.08), 0.0f, FenceShadow);
                    AddBox(FString::Printf(TEXT("DemoPerimeterRailHigh_%d"), static_cast<int32>(X)),
                        ToLocal({X, 274.0}, 0.0) + FVector(0, 0, 165), FVector(0.08, 6.3, 0.08), 0.0f, FenceMaterial);
                }

                // A windsock and segmented mast provide a recognizable human
                // scale landmark beside the runway without implying extra traffic.
                const FVector SockBase = ToLocal({-670.0, 68.0}, 0.0);
                if (CcByWindsockMesh != nullptr) {
                    AddStaticAsset(TEXT("DemoCCBYWindsock"), CcByWindsockMesh,
                        SockBase, FVector::OneVector, 90.0f);
                } else {
                    const auto SockOrange = CreateMaterial(FLinearColor(0.88f, 0.19f, 0.045f));
                    AddBox(TEXT("DemoWindsockPole"), SockBase + FVector(0, 0, 420), FVector(0.22, 0.22, 8.4), 0.0f, FenceMaterial);
                    AddBox(TEXT("DemoWindsockBoom"), SockBase + FVector(430, 0, 820), FVector(8.6, 0.16, 0.16), 0.0f, FenceMaterial);
                    for (int32 Band = 0; Band < 5; ++Band)
                        AddBox(FString::Printf(TEXT("DemoWindsockBand_%d"), Band), SockBase + FVector(900 + Band * 125, 0, 820),
                            FVector(2.3, 0.82, 0.16), 0.0f, Band % 2 == 0 ? SockOrange : Marking);
                }

                const auto PoleMaterial = CreateMaterial(FLinearColor(0.19f, 0.21f, 0.20f));
                const auto LampMaterial = CreateMaterial(FLinearColor(0.72f, 0.62f, 0.40f));
                for (const double X : {-520.0, 520.0}) for (const double Y : {338.0, 450.0}) {
                    const FString PoleName = FString::Printf(TEXT("DemoRampLight_%d_%d"), static_cast<int32>(X), static_cast<int32>(Y));
                    const FVector PoleBase = ToLocal({X, Y});
                    AddBox(PoleName + TEXT("_Mast"), PoleBase + FVector(0, 0, 900), FVector(0.34, 0.34, 18.0), 0.0f, PoleMaterial);
                    AddBox(PoleName + TEXT("_Arm"), PoleBase + FVector(0, -220, 1730), FVector(0.34, 4.4, 0.26), 0.0f, PoleMaterial);
                    AddBox(PoleName + TEXT("_Fixture"), PoleBase + FVector(0, -420, 1670), FVector(0.95, 0.62, 0.35), 0.0f, LampMaterial);
                    auto* Light = NewObject<UPointLightComponent>(this, *PoleName);
                    Light->SetupAttachment(SceneRoot);
                    Light->SetMobility(EComponentMobility::Movable);
                    Light->SetIntensity(18000.0f);
                    Light->SetAttenuationRadius(4200.0f);
                    Light->SetLightColor(FColor(255, 224, 184));
                    Light->SetCastShadows(false);
                    Light->SetWorldLocation(PoleBase + FVector(0, -420, 1640));
                    Light->RegisterComponent();
                }
                int32 BoxInstanceCount = 0;
                for (const FAirportBoxInstanceBatch& Batch : BoxInstanceBatches) {
                    if (Batch.Component != nullptr) BoxInstanceCount += Batch.Component->GetInstanceCount();
                }
                UE_LOG(LogRampLab, Display, TEXT("Demo Airport environment built from simulator design: regions=%d stands=%d support=%d runway=%d terrain_mesh=%s fence_instances=%d tree_mesh=%s tree_instance_component=HISM tree_instances=%d near_field_tree_mesh=%s near_field_tree_instances=%d fuel_storage_tanks=%d parking_stalls=%d parking_cars=%d runway_edge_lights=%d taxiway_edge_lights=%d segment_batches=%d segment_instances=%d box_batches=%d box_instances=%d; local meters at 100 cm/m; static dressing has no collision"),
                    static_cast<int32>(Design.regions.size()), static_cast<int32>(Design.stands.size()),
                    static_cast<int32>(Design.support_areas.size()), static_cast<int32>(Design.runways.size()),
                    DemoAirportTerrainMesh != nullptr ? *DemoAirportTerrainMesh->GetName() : TEXT("flat_fallback"),
                    FencePosts->GetInstanceCount(),
                    BroadleafTreeMesh != nullptr ? *BroadleafTreeMesh->GetName() : TEXT("missing"), TreeCount,
                    NearFieldBroadleafTreeMesh != nullptr ? *NearFieldBroadleafTreeMesh->GetName() : TEXT("missing"), NearFieldTreeCount,
                    FuelStorageTankCount, ParkingStallCount, ParkingCarCount,
                    RunwayLightCount, TaxiwayLightCount, AirportSegmentBatches.Num(), AirportSegmentInstanceCount,
                    BoxInstanceBatches.Num(), BoxInstanceCount);
                return;
            }
        }
    }

    FString ScenarioPath;
    FParse::Value(FCommandLine::Get(), TEXT("RampLabScenarioFile="), ScenarioPath);
    FString ScenarioText;
    TSharedPtr<FJsonObject> ScenarioRoot;
    if (!ScenarioPath.IsEmpty() && FFileHelper::LoadFileToString(ScenarioText, *ScenarioPath)) {
        const auto JsonReader = TJsonReaderFactory<>::Create(ScenarioText);
        FJsonSerializer::Deserialize(JsonReader, ScenarioRoot);
    }
    const auto Airport = ScenarioRoot.IsValid() ? ScenarioRoot->GetObjectField(TEXT("airport")) : nullptr;
    const auto Features = Airport.IsValid() ? Airport->GetObjectField(TEXT("features")) : nullptr;
    bool bKauoCalibration = false;
    if (Features.IsValid()) Features->TryGetBoolField(TEXT("kauo_calibrated"), bKauoCalibration);

    if (bKauoCalibration) {
        const bool bGeospatialWireframe = FParse::Param(FCommandLine::Get(), TEXT("RampLabGeospatialWireframe"));
        const FRampLabAirportPlacement Placement = FRampLabAirportPlacement::Load();
        const auto ToOverlay = [&Placement](double X, double Y) {
            return Placement.ToUnreal({X, Y}, -Placement.OperationalLayerHeightCm);
        };
        const auto AddSegment = [this, &ToOverlay](const FString& Name, double X1, double Y1, double X2, double Y2,
            double WidthMeters, UMaterialInstanceDynamic* Material) {
            const FVector A = ToOverlay(X1, Y1) + FVector(0.0, 0.0, 25.0);
            const FVector B = ToOverlay(X2, Y2) + FVector(0.0, 0.0, 25.0);
            const FVector Delta = B - A;
            const FVector Center = (A + B) * 0.5f;
            const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X));
            AddBox(Name, Center, FVector(Delta.Size2D() / 100.0, WidthMeters, 0.35), Yaw, Material);
        };

        const auto Runways = Features->GetArrayField(TEXT("runways"));
        for (const auto& Value : Runways) {
            const auto RunwayInfo = Value->AsObject();
            if (!RunwayInfo.IsValid()) continue;
            const auto Center = RunwayInfo->GetObjectField(TEXT("center_local_m"));
            double CenterX = 0.0, CenterY = 0.0, Length = 0.0, Width = 0.0, Bearing = 0.0;
            if (!Center.IsValid() || !Center->TryGetNumberField(TEXT("x"), CenterX)
                || !Center->TryGetNumberField(TEXT("y"), CenterY)
                || !RunwayInfo->TryGetNumberField(TEXT("length_m"), Length)
                || !RunwayInfo->TryGetNumberField(TEXT("width_m"), Width)
                || !RunwayInfo->TryGetNumberField(TEXT("true_heading_degrees_from_first_threshold"), Bearing)) continue;

            // Convert the true bearing to a unit vector in the simulator's XY frame.
            const double LocalBearing = FMath::DegreesToRadians(Bearing - (Placement.SimulationHeadingDegrees - 90.0));
            const double AxisX = FMath::Sin(LocalBearing);
            const double AxisY = FMath::Cos(LocalBearing);
            const FString Identifier = RunwayInfo->GetStringField(TEXT("identifier"));
            const FString RunwayName = TEXT("KAUO_Runway_") + Identifier.Replace(TEXT("/"), TEXT("_"));
            const double HalfLength = Length * 0.5;
            if (bGeospatialWireframe) {
                const double HalfWidth = Width * 0.5;
                for (const double Side : {-1.0, 1.0}) {
                    const double OffsetX = -AxisY * HalfWidth * Side;
                    const double OffsetY = AxisX * HalfWidth * Side;
                    AddSegment(RunwayName + (Side < 0.0 ? TEXT("_EdgeA") : TEXT("_EdgeB")),
                        CenterX - AxisX * HalfLength + OffsetX, CenterY - AxisY * HalfLength + OffsetY,
                        CenterX + AxisX * HalfLength + OffsetX, CenterY + AxisY * HalfLength + OffsetY,
                        1.2, Marking);
                }
            } else {
                AddSegment(RunwayName, CenterX - AxisX * HalfLength, CenterY - AxisY * HalfLength,
                    CenterX + AxisX * HalfLength, CenterY + AxisY * HalfLength, Width, RunwayMaterial);
            }
            if (!bGeospatialWireframe) {
                const double HalfWidth = Width * 0.5;
                for (const double Side : {-1.0, 1.0}) {
                    const double OffsetX = -AxisY * (HalfWidth - 1.0) * Side;
                    const double OffsetY = AxisX * (HalfWidth - 1.0) * Side;
                    AddSegment(RunwayName + (Side < 0.0 ? TEXT("_EdgeA") : TEXT("_EdgeB")),
                        CenterX - AxisX * HalfLength + OffsetX, CenterY - AxisY * HalfLength + OffsetY,
                        CenterX + AxisX * HalfLength + OffsetX, CenterY + AxisY * HalfLength + OffsetY, 0.75, Marking);
                }
                for (double Along = -HalfLength + 45.0; Along < HalfLength - 30.0; Along += 60.0) {
                    AddSegment(RunwayName + TEXT("_CenterlineDash"), CenterX + AxisX * Along, CenterY + AxisY * Along,
                        CenterX + AxisX * FMath::Min(Along + 30.0, HalfLength - 20.0),
                        CenterY + AxisY * FMath::Min(Along + 30.0, HalfLength - 20.0), 0.45, Marking);
                }
                const int32 StripeCount = Width > 25.0 ? 6 : 4;
                for (const double End : {-1.0, 1.0}) {
                    const double ThresholdAlong = End * (HalfLength - 8.0);
                    for (int32 Stripe = 0; Stripe < StripeCount; ++Stripe) {
                        const double Across = (static_cast<double>(Stripe) - (StripeCount - 1) * 0.5) * (Width - 5.0) / StripeCount;
                        const double OffsetX = -AxisY * Across;
                        const double OffsetY = AxisX * Across;
                        AddSegment(RunwayName + TEXT("_Threshold"), CenterX + AxisX * ThresholdAlong + OffsetX,
                            CenterY + AxisY * ThresholdAlong + OffsetY,
                            CenterX + AxisX * (ThresholdAlong + End * 1.5) + OffsetX,
                            CenterY + AxisY * (ThresholdAlong + End * 1.5) + OffsetY, 1.0, Marking);
                    }
                }
                FString FirstDesignation, SecondDesignation;
                if (Identifier.Split(TEXT("/"), &FirstDesignation, &SecondDesignation)) {
                    const double TextOffset = HalfLength - 72.0;
                    for (const auto& Designation : {TPair<FString, double>(FirstDesignation, -1.0), TPair<FString, double>(SecondDesignation, 1.0)}) {
                        const double Along = Designation.Value * TextOffset;
                        const FVector TextPosition = ToOverlay(CenterX + AxisX * Along, CenterY + AxisY * Along) + FVector(0.0, 0.0, 65.0);
                        const FVector TextAhead = ToOverlay(CenterX + AxisX * (Along + Designation.Value), CenterY + AxisY * (Along + Designation.Value));
                        const FVector TextDirection = TextAhead - TextPosition;
                        auto* Number = NewObject<UTextRenderComponent>(this, *FString::Printf(TEXT("KAUO_RunwayDesignation_%s"), *Designation.Key));
                        Number->SetupAttachment(SceneRoot);
                        Number->SetText(FText::FromString(Designation.Key));
                        Number->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
                        Number->SetVerticalAlignment(EVerticalTextAligment::EVRTA_TextCenter);
                        Number->SetWorldSize(520.0f);
                        Number->SetTextRenderColor(FColor(245, 244, 231));
                        Number->SetWorldLocation(TextPosition);
                        Number->SetWorldRotation(FRotator(0.0f, FMath::RadiansToDegrees(FMath::Atan2(TextDirection.Y, TextDirection.X)), 0.0f));
                        Number->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                        Number->RegisterComponent();
                        AirportMarkings.Add(Number);
                    }
                }
            }
        }

        const auto ApronCenter = Features->GetObjectField(TEXT("apron_center_local_m"));
        const auto ApronSize = Features->GetObjectField(TEXT("apron_size_m"));
        if (ApronCenter.IsValid() && ApronSize.IsValid()) {
            double X = 0.0, Y = 0.0, Width = 0.0, Length = 0.0;
            if (ApronCenter->TryGetNumberField(TEXT("x"), X) && ApronCenter->TryGetNumberField(TEXT("y"), Y)
                && ApronSize->TryGetNumberField(TEXT("x"), Width) && ApronSize->TryGetNumberField(TEXT("y"), Length)) {
                // Keep the source imagery visible: the chart-graticule apron
                // bounds are approximate, so draw an outline rather than an
                // opaque slab that could imply a surveyed pavement boundary.
                const double HalfWidth = Width * 0.5;
                const double HalfLength = Length * 0.5;
                AddSegment(TEXT("KAUO_TerminalFboApron_North"), X - HalfWidth, Y + HalfLength,
                    X + HalfWidth, Y + HalfLength, 0.8, Marking);
                AddSegment(TEXT("KAUO_TerminalFboApron_South"), X - HalfWidth, Y - HalfLength,
                    X + HalfWidth, Y - HalfLength, 0.8, Marking);
                AddSegment(TEXT("KAUO_TerminalFboApron_East"), X + HalfWidth, Y - HalfLength,
                    X + HalfWidth, Y + HalfLength, 0.8, Marking);
                AddSegment(TEXT("KAUO_TerminalFboApron_West"), X - HalfWidth, Y - HalfLength,
                    X - HalfWidth, Y + HalfLength, 0.8, Marking);
            }
        }

        const auto Buildings = Features->GetArrayField(TEXT("buildings"));
        for (int32 Index = 0; Index < Buildings.Num(); ++Index) {
            const auto BuildingInfo = Buildings[Index]->AsObject();
            if (!BuildingInfo.IsValid()) continue;
            const auto Center = BuildingInfo->GetObjectField(TEXT("center_local_m"));
            const auto Size = BuildingInfo->GetObjectField(TEXT("size_m"));
            double X = 0.0, Y = 0.0, Width = 0.0, Length = 0.0, Heading = 0.0;
            if (!Center.IsValid() || !Size.IsValid() || !Center->TryGetNumberField(TEXT("x"), X)
                || !Center->TryGetNumberField(TEXT("y"), Y) || !Size->TryGetNumberField(TEXT("x"), Width)
                || !Size->TryGetNumberField(TEXT("y"), Length)
                || !BuildingInfo->TryGetNumberField(TEXT("heading_degrees"), Heading)) continue;
            const FString Name = BuildingInfo->GetStringField(TEXT("name"));
            const FString BuildingName = Name.Contains(TEXT("hangar"), ESearchCase::IgnoreCase) ? TEXT("Hangar") : TEXT("FBO");
            AddBox(TEXT("KAUO_Building_") + FString::FromInt(Index), ToOverlay(X, Y) + FVector(0.0, 0.0, 375.0), FVector(Width, Length, 7.5),
                Heading - 90.0f, Building);
            AddBox(TEXT("KAUO_BuildingRoof_") + FString::FromInt(Index), ToOverlay(X, Y) + FVector(0.0, 0.0, 820.0), FVector(Width + 1.5, Length + 1.5, 1.4),
                Heading - 90.0f, BuildingRoof);
            const FVector FacadeOffset = ToOverlay(X, Y - Length * 0.27) + FVector(0.0, 0.0, 400.0);
            AddBox(TEXT("KAUO_BuildingFacade_") + FString::FromInt(Index), FacadeOffset, FVector(Width * 0.74, 0.5, 3.0),
                Heading - 90.0f, CreateMaterial(BuildingName == TEXT("FBO") ? FLinearColor(0.10f, 0.25f, 0.29f) : FLinearColor(0.26f, 0.29f, 0.30f)));
            UE_LOG(LogRampLab, Verbose, TEXT("KAUO approximate landmark: %s"), *Name);
        }

        const auto Nodes = Airport->GetArrayField(TEXT("nodes"));
        const auto Edges = Airport->GetArrayField(TEXT("edges"));
        TMap<FString, FVector2D> NodePositions;
        for (const auto& Value : Nodes) {
            const auto Node = Value->AsObject();
            if (!Node.IsValid()) continue;
            FString Id;
            double X = 0.0, Y = 0.0;
            if (Node->TryGetStringField(TEXT("id"), Id) && Node->TryGetNumberField(TEXT("x_m"), X)
                && Node->TryGetNumberField(TEXT("y_m"), Y)) NodePositions.Add(Id, FVector2D(X, Y));
        }
        for (const auto& Value : Edges) {
            const auto Edge = Value->AsObject();
            if (!Edge.IsValid()) continue;
            FString From, To, Id;
            if (!Edge->TryGetStringField(TEXT("from"), From) || !Edge->TryGetStringField(TEXT("to"), To)
                || !Edge->TryGetStringField(TEXT("id"), Id) || !NodePositions.Contains(From) || !NodePositions.Contains(To)) continue;
            const FVector2D A = NodePositions[From], B = NodePositions[To];
            // The graph is an approximate operational route network. Render
            // its centerline only so it reads as guidance without inventing
            // pavement edges over the aerial basemap.
            AddSegment(TEXT("KAUO_TaxiCenter_") + Id, A.X, A.Y, B.X, B.Y, 0.65, TaxiMarking);
        }
        for (const auto& Node : NodePositions) {
            if (!Node.Key.Contains(TEXT("hold"), ESearchCase::IgnoreCase)) continue;
            for (const auto& EdgeValue : Edges) {
                const auto Edge = EdgeValue->AsObject();
                if (!Edge.IsValid()) continue;
                FString From, To;
                if (!Edge->TryGetStringField(TEXT("from"), From) || !Edge->TryGetStringField(TEXT("to"), To)) continue;
                const FString Other = From == Node.Key ? To : To == Node.Key ? From : FString();
                if (Other.IsEmpty() || !NodePositions.Contains(Other)) continue;
                FVector2D Direction = NodePositions[Other] - Node.Value;
                if (!Direction.Normalize()) continue;
                const FVector2D Across(-Direction.Y, Direction.X);
                for (int32 Bar = 0; Bar < 4; ++Bar) {
                    const FVector2D Center = Node.Value + Direction * (static_cast<double>(Bar) * 0.65);
                    const FVector2D A = Center - Across * 6.0;
                    const FVector2D B = Center + Across * 6.0;
                    AddSegment(TEXT("KAUO_HoldShort_") + Node.Key, A.X, A.Y, B.X, B.Y, 0.45, TaxiMarking);
                }
                break;
            }
        }
        UE_LOG(LogRampLab, Display, TEXT("KAUO airport overlay built from generated scenario geometry: runways=%d graph_edges=%d approximate_features=true"),
            Runways.Num(), Edges.Num());
        return;
    }

    // FAA-published runway dimensions; surrounding ramp/taxiway/building blocks are a
    // deliberately synthetic operational layer aligned for the RampLab demonstration.
    constexpr float RunwayYaw = -84.3f;
    AddBox(TEXT("Runway18_36"), FVector(-5000.0, 0.0, 0.0), FVector(1604.7, 30.5, 0.35), RunwayYaw, RunwayMaterial);
    AddBox(TEXT("RunwayCenterline"), FVector(-5000.0, 0.0, 25.0), FVector(1520.0, 0.7, 0.08), RunwayYaw, Marking);
    AddBox(TEXT("TaxiwayConnector"), FVector(10000.0, 0.0, 0.0), FVector(260.0, 18.0, 0.25), 0.0f, Taxiway);
    // The focused apron follows the three synthetic stands without covering
    // the surrounding real aerial context. It is intentionally not a claim
    // about Auburn's published ramp geometry.
    AddBox(TEXT("RampApron"), FVector(30000.0, 0.0, -10.0), FVector(115.0, 245.0, 0.25), 0.0f, Apron);
    AddBox(TEXT("Terminal"), FVector(39000.0, -13000.0, 700.0), FVector(92.0, 28.0, 14.0), RunwayYaw, Building);
    AddBox(TEXT("HangarEast"), FVector(44000.0, 7000.0, 550.0), FVector(48.0, 36.0, 11.0), RunwayYaw, Building);
    AddBox(TEXT("ServiceDepot"), FVector(8000.0, 0.0, 280.0), FVector(34.0, 24.0, 5.5), RunwayYaw, Building);
}

void ARampLabAirportEnvironment::AddBox(
    const FString& Name,
    FVector LocationCm,
    FVector SizeMeters,
    float YawDegrees,
    UMaterialInstanceDynamic* Material,
    bool bCastShadow)
{
    AddRotatedBox(Name, LocationCm, SizeMeters, FRotator(0.0, YawDegrees, 0.0), Material, bCastShadow);
}

void ARampLabAirportEnvironment::AddRotatedBox(
    const FString& Name,
    FVector LocationCm,
    FVector SizeMeters,
    FRotator Rotation,
    UMaterialInstanceDynamic* Material,
    bool bCastShadow)
{
    const FRampLabAirportPlacement Placement = FRampLabAirportPlacement::Load();
    UInstancedStaticMeshComponent* Batch = nullptr;
    for (const FAirportBoxInstanceBatch& Existing : BoxInstanceBatches) {
        if (Existing.Material == Material && Existing.bCastShadow == bCastShadow) {
            Batch = Existing.Component;
            break;
        }
    }
    if (Batch == nullptr) {
        const int32 BatchIndex = BoxInstanceBatches.Num();
        const FName ComponentName = *FString::Printf(TEXT("DemoAirportBoxBatch_%03d"), BatchIndex);
        Batch = NewObject<UInstancedStaticMeshComponent>(this, ComponentName);
        Batch->SetupAttachment(SceneRoot);
        Batch->SetStaticMesh(CubeMesh);
        Batch->SetMobility(EComponentMobility::Static);
        Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Batch->SetMaterial(0, Material);
        Batch->SetCastShadow(bCastShadow);
        Batch->RegisterComponent();
        StaticGeometry.Add(Batch);
        BoxInstanceBatches.Add({Material, Batch, bCastShadow});
    }

    const FTransform WorldTransform(
        Rotation,
        LocationCm + FVector(0.0, 0.0, Placement.OperationalLayerHeightCm),
        SizeMeters);
    Batch->AddInstance(WorldTransform, true);
}

void ARampLabAirportEnvironment::AddStaticAsset(
    const FString& Name, UStaticMesh* Asset, FVector LocationCm, FVector Scale,
    float YawDegrees, float RollDegrees, float PitchDegrees)
{
    if (Asset == nullptr) return;
    const FRampLabAirportPlacement Placement = FRampLabAirportPlacement::Load();
    const FName ComponentName = MakeUniqueObjectName(this, UStaticMeshComponent::StaticClass(), *Name);
    auto* Mesh = NewObject<UStaticMeshComponent>(this, ComponentName);
    Mesh->SetupAttachment(SceneRoot);
    Mesh->SetStaticMesh(Asset);
    // Static dressing uses its authored screen-size LODs. Forcing LOD0 across
    // the wide airport views needlessly submits nearly one million extra GSE
    // triangles; close equipment views can still select the detailed source LOD.
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    const FVector AssetLocation = LocationCm + FVector(0.0, 0.0, Placement.OperationalLayerHeightCm);
    const FRotator AssetRotation(PitchDegrees, YawDegrees, RollDegrees);
    const FTransform AssetWorldTransform(AssetRotation, AssetLocation, Scale);
    Mesh->SetRelativeTransform(AssetWorldTransform.GetRelativeTransform(SceneRoot->GetComponentTransform()));
    Mesh->SetMobility(EComponentMobility::Static);
    Mesh->RegisterComponent();
    if (Name == TEXT("DemoRampLabFboTerminal") && FboFacadeConcreteMaterial != nullptr) {
        const TArray<FStaticMaterial>& Slots = Asset->GetStaticMaterials();
        bool bBoundCladding = false;
        bool bReplacedMissingSafetyMaterial = false;
        for (int32 SlotIndex = 0; SlotIndex < Slots.Num(); ++SlotIndex) {
            const FString SlotName = Slots[SlotIndex].MaterialSlotName.ToString();
            if (SlotName.Contains(TEXT("mineral_composite_cladding"), ESearchCase::IgnoreCase)) {
                Mesh->SetMaterial(SlotIndex, FboFacadeConcreteMaterial);
                bBoundCladding = true;
            } else if (SlotName.Contains(TEXT("amber_safety_marker"), ESearchCase::IgnoreCase)
                && Asset->GetMaterial(SlotIndex) != nullptr
                && Asset->GetMaterial(SlotIndex)->GetName() == TEXT("WorldGridMaterial")) {
                // The terminal FBX importer leaves this authored amber slot on
                // Unreal's checkerboard fallback. Replace the imported fallback
                // with the source model's project-authored safety color.
                Mesh->SetMaterial(SlotIndex, CreateMaterial(FLinearColor(0.92f, 0.46f, 0.045f)));
                bReplacedMissingSafetyMaterial = true;
            }
        }
        UE_LOG(LogRampLab, Display, TEXT("Goal 53 FBO material bindings: cladding=%s amber_fallback_replaced=%s slots=%d"),
            bBoundCladding ? TEXT("true") : TEXT("false"),
            bReplacedMissingSafetyMaterial ? TEXT("true") : TEXT("false"), Slots.Num());
    }
    if (Name.StartsWith(TEXT("DemoGPL2"))) {
        UE_LOG(LogRampLab, Display, TEXT("Goal 53 static asset adapter: name=%s location=%s rotation=%s bounds=%s"),
            *Name, *Mesh->GetComponentLocation().ToString(), *Mesh->GetComponentRotation().ToString(),
            *Mesh->Bounds.BoxExtent.ToString());
    }
    StaticGeometry.Add(Mesh);
}

UMaterialInstanceDynamic* ARampLabAirportEnvironment::CreateMaterial(FLinearColor Color)
{
    auto* Material = UMaterialInstanceDynamic::Create(
        BaseMaterial != nullptr ? BaseMaterial : UMaterial::GetDefaultMaterial(MD_Surface), this);
    Material->SetVectorParameterValue(TEXT("Color"), Color);
    Material->SetVectorParameterValue(TEXT("BaseColor"), Color);
    return Material;
}
