#include "Chenghuai/ChenghuaiTable.h"

#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "MuseeVision.h"

namespace ChenghuaiTable
{
	namespace Kit = ChenghuaiKit;

	// chenghuai_joinery.py emits a little-endian JN01 assembly. Dimensions
	// are measured from its floor and lower plan corner, in millimetres.
	// Each part has two additional grain axes for the saw in Aevum.
	struct FMember
	{
		FString Name;
		int32 Num;
		const uint8* Points;
	};
	static constexpr int32 Stride = 8 * sizeof(float);

	static bool Inspect(const TArray<uint8>& Bytes, const FVector& Size, TArray<FMember>& Members)
	{
		if (Bytes.Num() < 32 || FMemory::Memcmp(Bytes.GetData(), "JN01", 4)) { return false; }
		const uint8* Data = Bytes.GetData();
		uint32 Count;
		FMemory::Memcpy(&Count, Data + 4, sizeof(Count));
		if (Count < 1 || Count > 96) { return false; }
		double Bounds[3];
		FMemory::Memcpy(Bounds, Data + 8, sizeof(Bounds));
		for (int32 J = 0; J < 3; ++J)
		{
			if (!FMath::IsNearlyEqual(Size[J], Bounds[J], .001)) { return false; }
		}
		int32 Offset = 32;
		for (uint32 I = 0; I < Count; ++I)
		{
			if (Bytes.Num() - Offset < 76) { return false; }
			const ANSICHAR* Name = reinterpret_cast<const ANSICHAR*>(Data + Offset);
			if (!Name[0] || Name[47]) { return false; }
			for (int32 N = 0; Name[N]; ++N)
			{
				if (Name[N] < 32 || Name[N] > 126) { return false; }
			}
			uint32 Num;
			FMemory::Memcpy(&Num, Data + Offset + 48, sizeof(Num));
			Offset += 76;
			if (Num < 12 || Num % 3 || Num > 250000 || int32(Num) > (Bytes.Num() - Offset) / Stride)
			{
				return false;
			}
			Members.Add(FMember{ ANSI_TO_TCHAR(Name), int32(Num), Data + Offset });
			for (uint32 V = 0; V < Num; ++V, Offset += Stride)
			{
				float P[8];
				FMemory::Memcpy(P, Data + Offset, Stride);
				for (float C : P) { if (!FMath::IsFinite(C) || FMath::Abs(C) > 5000.f) { return false; } }
				if (!FMath::IsNearlyEqual(FVector(P[3], P[4], P[5]).SizeSquared(), 1., .001)) { return false; }
				if (P[0] < -.001 || P[1] < -.001 || P[2] < -.001 ||
					P[0] > Size.X + .001 || P[1] > Size.Y + .001 || P[2] > Size.Z + 25.001) { return false; }
			}
		}
		return Offset == Bytes.Num();
	}

	bool Install(Kit::FPart& Timber, const TCHAR* Room, const Kit::FLocal& Local,
		double U0, double U1, double V0, double V1, double Floor, double Height)
	{
		const FString File = FPaths::ProjectDir() / TEXT("SourceArt/Chenghuai/Tables") / (FString(Room) + TEXT(".chft"));
		if (!FPaths::FileExists(File)) { return false; }

		// Validate all members before adding a single face to the frame.
		TArray<uint8> Bytes;
		TArray<FMember> Members;
		const FVector Size = FVector(U1 - U0, V1 - V0, Height) * 1000.;
		if (!FFileHelper::LoadFileToArray(Bytes, *File) || !Inspect(Bytes, Size, Members))
		{
			UE_LOG(LogMusee, Error, TEXT("Invalid table or stale dimensions at %s"), *File);
			return false;
		}
		// JN01 winds counter-clockwise. A reflected room frame, as in
		// Changnan, already reverses it to Unreal's clockwise exterior.
		const bool bMirror = Kit::Cross2(Local.U, Local.V) < 0.;
		Kit::FMeshData& M = Timber.M;
		for (const FMember& Member : Members)
		{
			Timber.Begin(Member.Name);
			for (int32 I = 0; I < Member.Num; I += 3)
			{
				const int32 A = M.Positions.Num();
				for (int32 J = 0; J < 3; ++J)
				{
					float P[8];
					FMemory::Memcpy(P, Member.Points + (I + J) * Stride, Stride);
					M.Vertex(Local.P(U0 + P[0] * .001, V0 + P[1] * .001, Floor + P[2] * .001),
						Local.Dir(P[3], P[4], P[5]), FVector2D(P[6], P[7]));
				}
				M.Indices.Append({ A, A + (bMirror ? 1 : 2), A + (bMirror ? 2 : 1) });
			}
		}
		return true;
	}
}
